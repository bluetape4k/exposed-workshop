package exposed.examples.dml

import org.jetbrains.exposed.v1.core.ResultRow
import org.jetbrains.exposed.v1.core.and
import org.jetbrains.exposed.v1.core.dao.id.IntIdTable
import org.jetbrains.exposed.v1.core.eq
import org.jetbrains.exposed.v1.core.plus
import org.jetbrains.exposed.v1.jdbc.JdbcTransaction
import org.jetbrains.exposed.v1.jdbc.insertAndGetId
import org.jetbrains.exposed.v1.jdbc.selectAll
import org.jetbrains.exposed.v1.jdbc.update

/** 낙관적 동시성 제어 예제에서 사용하는 version column 테이블입니다. */
internal object OptimisticDocuments : IntIdTable("optimistic_documents") {
    val title = varchar("title", 200)
    val entityVersion = integer("entity_version").default(0)
}

/** JDBC consumer가 읽은 row의 값과 version을 함께 보관하는 snapshot입니다. */
internal data class VersionedDocument(
    val id: Int,
    val title: String,
    val entityVersion: Int,
)

/** 같은 snapshot으로 이미 변경된 row를 갱신하려 할 때 발생합니다. */
internal class OptimisticLockConflictException(
    val entityId: Int,
    val expectedVersion: Int,
    val actualVersion: Int,
) : IllegalStateException(
    "Optimistic lock conflict for entity $entityId: expected version $expectedVersion, actual version $actualVersion",
)

/** optimistic update 대상 row가 더 이상 존재하지 않을 때 발생합니다. */
internal class OptimisticLockMissingRowException(
    val entityId: Int,
) : IllegalStateException("Optimistic update target does not exist: $entityId")

/**
 * Exposed JDBC DSL만 사용해 version 조건부 update를 수행하는 consumer helper입니다.
 *
 * update 조건에 ID와 version을 함께 넣고 affected row 수를 확인하므로,
 * raw SQL 문자열 조합 없이 lost update를 감지할 수 있습니다.
 */
internal class JdbcOptimisticLockingRepository {

    fun JdbcTransaction.insert(title: String): VersionedDocument {
        val id = OptimisticDocuments.insertAndGetId {
            it[OptimisticDocuments.title] = title
        }.value
        return findById(id) ?: error("Inserted document was not found: $id")
    }

    fun JdbcTransaction.findById(id: Int): VersionedDocument? =
        OptimisticDocuments
            .selectAll()
            .where { OptimisticDocuments.id eq id }
            .singleOrNull()
            ?.toVersionedDocument()

    fun JdbcTransaction.update(
        expected: VersionedDocument,
        newTitle: String,
    ): VersionedDocument {
        val affectedRows = OptimisticDocuments.update(
            where = {
                (OptimisticDocuments.id eq expected.id) and
                    (OptimisticDocuments.entityVersion eq expected.entityVersion)
            },
        ) {
            it[OptimisticDocuments.title] = newTitle
            it[OptimisticDocuments.entityVersion] = OptimisticDocuments.entityVersion + 1
        }

        if (affectedRows == 0) {
            val current = requireById(expected.id)
            throw OptimisticLockConflictException(
                entityId = expected.id,
                expectedVersion = expected.entityVersion,
                actualVersion = current.entityVersion,
            )
        }

        return requireById(expected.id)
    }

    fun JdbcTransaction.forceUpdateTitle(id: Int, newTitle: String): Int =
        OptimisticDocuments.update({ OptimisticDocuments.id eq id }) {
            it[OptimisticDocuments.title] = newTitle
        }

    private fun JdbcTransaction.requireById(id: Int): VersionedDocument =
        findById(id) ?: throw OptimisticLockMissingRowException(id)
}

private fun ResultRow.toVersionedDocument(): VersionedDocument =
    VersionedDocument(
        id = this[OptimisticDocuments.id].value,
        title = this[OptimisticDocuments.title],
        entityVersion = this[OptimisticDocuments.entityVersion],
    )
