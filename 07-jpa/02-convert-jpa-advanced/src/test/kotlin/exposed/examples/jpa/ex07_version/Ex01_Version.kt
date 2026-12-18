package exposed.examples.jpa.ex07_version

import exposed.shared.tests.AbstractExposedTest
import exposed.shared.tests.TestDB
import exposed.shared.tests.withTables
import io.bluetape4k.assertions.assertFailsWith
import io.bluetape4k.assertions.shouldBeEqualTo
import io.bluetape4k.assertions.shouldBeFalse
import io.bluetape4k.assertions.shouldBeTrue
import io.bluetape4k.assertions.shouldNotBeEmpty
import io.bluetape4k.assertions.shouldNotBeNull
import io.bluetape4k.exposed.core.auditable.AuditableIntIdTable
import io.bluetape4k.exposed.core.auditable.UserContext
import io.bluetape4k.exposed.core.repository.OptimisticLockConflictException
import io.bluetape4k.exposed.dao.versioned.VersionedAuditableEntity
import io.bluetape4k.logging.debug
import io.bluetape4k.logging.info
import org.jetbrains.exposed.v1.core.and
import org.jetbrains.exposed.v1.core.dao.id.EntityID
import org.jetbrains.exposed.v1.core.eq
import org.jetbrains.exposed.v1.core.plus
import org.jetbrains.exposed.v1.dao.EntityClass
import org.jetbrains.exposed.v1.dao.entityCache
import org.jetbrains.exposed.v1.dao.flushCache
import org.jetbrains.exposed.v1.jdbc.insertAndGetId
import org.jetbrains.exposed.v1.jdbc.selectAll
import org.jetbrains.exposed.v1.jdbc.update
import org.jetbrains.exposed.v1.jdbc.upsert
import org.junit.jupiter.api.Assumptions
import org.junit.jupiter.params.ParameterizedTest
import org.junit.jupiter.params.provider.MethodSource

/**
 * 05-exposed-dml/01-dml/ Ex04_Upsert 를 참고하세요.
 */
class Ex01_Version: AbstractExposedTest() {

    // 이 데이터베이스들은 ON 절의 키 컬럼이 파생 소스 테이블(USING 절)에 포함되어야 한다.
    private val upsertViaMergeDB = TestDB.ALL_H2

    /** version predicate와 네 가지 audit field를 함께 관찰하는 consumer table입니다. */
    internal object Products: AuditableIntIdTable("products") {
        val name = varchar("name", 50)
        val price = decimal("price", 10, 2)
        val version = integer("version").default(0)
    }

    /**
     * `bluetape4k-exposed-dao`의 원자적 단건 flush를 사용하는 예제 Entity입니다.
     *
     * 버전은 호출자가 직접 증가시키지 않고 production API의 [nextVersion]이
     * 조건부 UPDATE의 성공 시점에 계산합니다.
     */
    internal class Product(id: EntityID<Int>): VersionedAuditableEntity<Int, Int>(
        id = id,
        versionColumn = Products.version,
        updatedAtColumn = Products.updatedAt,
    ) {
        companion object: EntityClass<Int, Product>(Products)

        var name by Products.name
        var price by Products.price
        override var version by Products.version
        override fun nextVersion(currentVersion: Int): Int = currentVersion + 1

        override var createdBy by Products.createdBy
        override var createdAt by Products.createdAt
        override var updatedBy by Products.updatedBy
        override var updatedAt by Products.updatedAt
    }

    @ParameterizedTest
    @MethodSource(ENABLE_DIALECTS_METHOD)
    fun `published DAO entity flush applies atomic optimistic locking`(testDB: TestDB) {
        withTables(testDB, Products) {
            val id = UserContext.withUser("author") {
                Product.new {
                    name = "Product A"
                    price = 100.0.toBigDecimal()
                }.id.value
            }
            entityCache.clear()

            val winner = Product.findById(id).shouldNotBeNull()
            entityCache.clear(flush = false)
            val stale = Product.findById(id).shouldNotBeNull()
            winner.version shouldBeEqualTo stale.version

            entityCache.store(winner)
            UserContext.withUser("winner") {
                winner.name = "winner"
                winner.flush().shouldBeTrue()
            }

            entityCache.clear(flush = false)
            entityCache.store(stale)
            UserContext.withUser("loser") {
                stale.name = "stale"
                assertFailsWith<OptimisticLockConflictException> {
                    stale.flush()
                }
            }

            val row = Products.selectAll().single()
            row[Products.name] shouldBeEqualTo "winner"
            row[Products.version] shouldBeEqualTo 1
            row[Products.updatedBy] shouldBeEqualTo "winner"
            row[Products.updatedAt].shouldNotBeNull()
        }
    }

    @ParameterizedTest
    @MethodSource(ENABLE_DIALECTS_METHOD)
    fun `update versioned record`(testDB: TestDB) {
        withTables(testDB, Products) {
            // Insert a product with version 0
            val id = Products.insertAndGetId {
                it[name] = "Product A"
                it[price] = 100.0.toBigDecimal()
            }
            Products.selectAll().forEach {
                log.info { "Product: ${it[Products.name]}, Price: ${it[Products.price]}, Version: ${it[Products.version]}" }
            }

            // 초기 version 값을 검증한다.
            val updatedRows = Products.update({ Products.id eq id and (Products.version eq 0) }) {
                it[name] = "Updated Product A"
                it[version] = Products.version + 1
            }
            Products.selectAll().forEach {
                log.info { "Product: ${it[Products.name]}, Price: ${it[Products.price]}, Version: ${it[Products.version]}" }
            }
            updatedRows shouldBeEqualTo 1

            // 앞서 업데이트가 되었기 때문에 version=0 인 레코드는 없다.
            val updatedRows2 = Products.update({ Products.id eq id and (Products.version eq 0) }) {
                it[name] = "Updated Product A"
                it[version] = Products.version + 1
            }
            Products.selectAll().forEach {
                log.info { "Product: ${it[Products.name]}, Price: ${it[Products.price]}, Version: ${it[Products.version]}" }
            }
            updatedRows2 shouldBeEqualTo 0
        }
    }

    @ParameterizedTest
    @MethodSource(ENABLE_DIALECTS_METHOD)
    fun `conflict preserves pending write and refresh retry uses the latest version`(testDB: TestDB) {
        withTables(testDB, Products) {
            val id = UserContext.withUser("author") {
                Product.new {
                    name = "Product A"
                    price = 100.0.toBigDecimal()
                }.id.value
            }
            entityCache.clear()
            val stale = Product.findById(id).shouldNotBeNull()

            Products.update({ Products.id eq id }) {
                it[name] = "winner"
                it[version] = 2
                it[updatedBy] = "winner"
            }

            UserContext.withUser("loser") {
                stale.name = "stale"
                assertFailsWith<OptimisticLockConflictException> {
                    stale.flush()
                }
            }

            stale.version shouldBeEqualTo 0
            stale.name shouldBeEqualTo "stale"
            stale.writeValues.shouldNotBeEmpty()
            Products.selectAll().single()[Products.name] shouldBeEqualTo "winner"

            stale.refresh(flush = false)
            UserContext.withUser("retry") {
                stale.name = "retry"
                stale.flush().shouldBeTrue()
            }
            stale.version shouldBeEqualTo 3
            Products.selectAll().single()[Products.version] shouldBeEqualTo 3
            Products.selectAll().single()[Products.updatedBy] shouldBeEqualTo "retry"
        }
    }

    @ParameterizedTest
    @MethodSource(ENABLE_DIALECTS_METHOD)
    fun `no-op flush returns false and persisted batch flush is rejected`(testDB: TestDB) {
        withTables(testDB, Products) {
            val id = UserContext.withUser("author") {
                Product.new {
                    name = "Product A"
                    price = 100.0.toBigDecimal()
                }.id.value
            }
            entityCache.clear()
            val product = Product.findById(id).shouldNotBeNull()

            product.flush().shouldBeFalse()
            product.version shouldBeEqualTo 0
            product.updatedBy shouldBeEqualTo null

            product.name = "batch attempt"
            assertFailsWith<UnsupportedOperationException> {
                flushCache()
            }
            product.refresh(flush = false)
            product.name shouldBeEqualTo "Product A"
            product.version shouldBeEqualTo 0
        }
    }


    @ParameterizedTest
    @MethodSource(ENABLE_DIALECTS_METHOD)
    fun `upsert versioned record`(testDB: TestDB) {
        Assumptions.assumeTrue { testDB in TestDB.ALL_POSTGRES }
        withTables(testDB, Products) {
            // INSERT
            val upsertedRows = Products.upsert(onUpdate = { it[Products.version] = Products.version + 1 }) {
                if (testDB in upsertViaMergeDB) {
                    it[Products.id] = 1
                }
                it[Products.name] = "Product B"
                it[Products.price] = 200.0.toBigDecimal()
                it[Products.version] = 0
            }
            log.debug { "upserted rows=$upsertedRows" }
            Products.selectAll().forEach {
                log.info { "Product: ${it[Products.name]}, Price: ${it[Products.price]}, Version: ${it[Products.version]}" }
            }

            // UPDATE 된다. (id=2, version=1)
            val results = Products.upsert(Products.id, onUpdate = { it[Products.version] = Products.version + 1 }) {
                if (testDB in upsertViaMergeDB)
                    it[Products.id] = 2
                else
                    it[Products.id] = 1
                it[Products.name] = "Product B - Updated"
                it[Products.price] = 300.0.toBigDecimal()
                it[Products.version] = 0
            }
            Products.selectAll().forEach {
                log.info { "Product: ${it[Products.name]}, Price: ${it[Products.price]}, Version: ${it[Products.version]}" }
            }
            results.insertedCount shouldBeEqualTo 1

            // UPDATE 된다.
            // assertFailsWith<ExposedSQLException> {
            val failed = Products.upsert(
                keys = arrayOf(Products.id),
                onUpdate = { it[Products.version] = Products.version + 1 },
                where = { Products.id eq 1 and (Products.version eq 0) }) {
                it[Products.id] = 1
                it[Products.name] = "Product B - Updated 2"
                it[Products.price] = 300.0.toBigDecimal()
                it[Products.version] = 0
            }
            failed.insertedCount shouldBeEqualTo 0
            // }
            Products.selectAll().forEach {
                log.info { "Product: ${it[Products.name]}, Price: ${it[Products.price]}, Version: ${it[Products.version]}" }
            }
        }
    }
}
