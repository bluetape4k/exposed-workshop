package exposed.examples.dml

import exposed.shared.tests.AbstractExposedTest
import exposed.shared.tests.TestDB
import exposed.shared.tests.withTables
import io.bluetape4k.assertions.assertFailsWith
import io.bluetape4k.assertions.shouldBeEqualTo
import io.bluetape4k.assertions.shouldBeNull
import io.bluetape4k.assertions.shouldNotBeNull
import org.jetbrains.exposed.v1.jdbc.transactions.inTopLevelTransaction
import org.jetbrains.exposed.v1.jdbc.transactions.transactionManager
import org.junit.jupiter.params.ParameterizedTest
import org.junit.jupiter.params.provider.MethodSource

/**
 * version column을 조건에 포함한 JDBC optimistic locking 예제.
 *
 * 두 writer가 같은 snapshot을 읽었을 때 먼저 반영된 writer만 성공하고,
 * stale writer는 충돌 예외를 받는다. 충돌 뒤에는 최신 snapshot으로 다시
 * 시도해야 하며, 예외가 발생한 트랜잭션의 rollback도 호출자가 책임진다.
 */
class Ex24_OptimisticLock : AbstractExposedTest() {

    @ParameterizedTest
    @MethodSource(ENABLE_DIALECTS_METHOD)
    fun `조건부 update는 version을 증가시키고 새 값을 반환한다`(testDB: TestDB) {
        withTables(testDB, OptimisticDocuments) {
            val repository = JdbcOptimisticLockingRepository()
            with(repository) {
                val initial = insert("초기 제목")

                val updated = update(initial, "첫 번째 writer")

                updated.title shouldBeEqualTo "첫 번째 writer"
                updated.entityVersion shouldBeEqualTo initial.entityVersion + 1
                findById(initial.id).shouldNotBeNull() shouldBeEqualTo updated
            }
        }
    }

    @ParameterizedTest
    @MethodSource(ENABLE_DIALECTS_METHOD)
    fun `stale writer는 충돌하고 최신 version으로 재시도할 수 있다`(testDB: TestDB) {
        withTables(testDB, OptimisticDocuments) {
            val repository = JdbcOptimisticLockingRepository()
            with(repository) {
                val initial = insert("초기 제목")
                commit()

                val database = db
                val writerA = inTopLevelTransaction(
                    db = database,
                    transactionIsolation = database.transactionManager.defaultIsolationLevel,
                ) {
                    maxAttempts = 1
                    findById(initial.id).shouldNotBeNull()
                }

                val writerB = inTopLevelTransaction(
                    db = database,
                    transactionIsolation = database.transactionManager.defaultIsolationLevel,
                ) {
                    maxAttempts = 1
                    findById(initial.id).shouldNotBeNull()
                }

                val winner = inTopLevelTransaction(
                    db = database,
                    transactionIsolation = database.transactionManager.defaultIsolationLevel,
                ) {
                    maxAttempts = 1
                    update(writerA, "writer A")
                }

                val conflict = assertFailsWith<OptimisticLockConflictException> {
                    inTopLevelTransaction(
                        db = database,
                        transactionIsolation = database.transactionManager.defaultIsolationLevel,
                    ) {
                        maxAttempts = 1
                        update(writerB, "writer B")
                    }
                }
                conflict.entityId shouldBeEqualTo initial.id
                conflict.expectedVersion shouldBeEqualTo writerB.entityVersion
                conflict.actualVersion shouldBeEqualTo winner.entityVersion

                val retry = inTopLevelTransaction(
                    db = database,
                    transactionIsolation = database.transactionManager.defaultIsolationLevel,
                ) {
                    maxAttempts = 1
                    update(findById(initial.id).shouldNotBeNull(), "writer B")
                }

                retry.title shouldBeEqualTo "writer B"
                retry.entityVersion shouldBeEqualTo winner.entityVersion + 1
            }
        }
    }

    @ParameterizedTest
    @MethodSource(ENABLE_DIALECTS_METHOD)
    fun `존재하지 않는 row는 stale 충돌과 구분한다`(testDB: TestDB) {
        withTables(testDB, OptimisticDocuments) {
            val repository = JdbcOptimisticLockingRepository()
            with(repository) {
                val missing = VersionedDocument(id = Int.MAX_VALUE, title = "없음", entityVersion = 0)

                val failure = assertFailsWith<OptimisticLockMissingRowException> {
                    update(missing, "새 제목")
                }

                failure.entityId shouldBeEqualTo missing.id
                findById(missing.id).shouldBeNull()
            }
        }
    }

    @ParameterizedTest
    @MethodSource(ENABLE_DIALECTS_METHOD)
    fun `충돌 뒤 명시적으로 rollback하면 같은 transaction의 변경을 되돌린다`(testDB: TestDB) {
        withTables(testDB, OptimisticDocuments) {
            val repository = JdbcOptimisticLockingRepository()
            with(repository) {
                val initial = insert("초기 제목")
                val winnerSnapshot = findById(initial.id).shouldNotBeNull()
                val staleSnapshot = findById(initial.id).shouldNotBeNull()
                update(winnerSnapshot, "winner")
                commit()

                forceUpdateTitle(initial.id, "rollback 대상")
                assertFailsWith<OptimisticLockConflictException> {
                    update(staleSnapshot, "stale writer")
                }
                rollback()

                findById(initial.id).shouldNotBeNull().title shouldBeEqualTo "winner"
            }
        }
    }
}
