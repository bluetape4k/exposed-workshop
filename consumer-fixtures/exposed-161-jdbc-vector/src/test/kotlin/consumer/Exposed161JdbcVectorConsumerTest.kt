package consumer

import io.bluetape4k.assertions.assertFailsWith
import io.bluetape4k.assertions.shouldBeEqualTo
import io.bluetape4k.assertions.shouldBeFalse
import io.bluetape4k.assertions.shouldBeNull
import io.bluetape4k.assertions.shouldContain
import io.bluetape4k.exposed.mysql8.vector.MysqlVectorSupport
import io.bluetape4k.exposed.mysql8.vector.mysqlCosineDistance
import io.bluetape4k.exposed.mysql8.vector.mysqlVector
import io.bluetape4k.junit5.coroutines.runSuspendIO
import io.mockk.every
import io.mockk.mockk
import org.jetbrains.exposed.v1.core.DatabaseApi
import org.jetbrains.exposed.v1.core.InternalApi
import org.jetbrains.exposed.v1.core.QueryBuilder
import org.jetbrains.exposed.v1.core.Table
import org.jetbrains.exposed.v1.core.Transaction
import org.jetbrains.exposed.v1.core.Version
import org.jetbrains.exposed.v1.core.eq
import org.jetbrains.exposed.v1.core.transactions.withThreadLocalTransaction
import org.jetbrains.exposed.v1.core.vendors.DatabaseDialect
import org.jetbrains.exposed.v1.core.vendors.MysqlDialect
import org.jetbrains.exposed.v1.jdbc.Database
import org.jetbrains.exposed.v1.jdbc.SchemaUtils
import org.jetbrains.exposed.v1.jdbc.insert
import org.jetbrains.exposed.v1.jdbc.select
import org.jetbrains.exposed.v1.jdbc.selectAll
import org.jetbrains.exposed.v1.jdbc.transactions.TransactionManager
import org.jetbrains.exposed.v1.jdbc.transactions.transaction
import org.jetbrains.exposed.v1.jdbc.update
import org.junit.jupiter.api.AfterAll
import org.junit.jupiter.api.BeforeAll
import org.junit.jupiter.api.Test
import org.junit.jupiter.api.TestInstance
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable
import org.testcontainers.mysql.MySQLContainer
import org.testcontainers.utility.DockerImageName

@TestInstance(TestInstance.Lifecycle.PER_CLASS)
class Exposed161JdbcVectorConsumerTest {

    private var container: MySQLContainer? = null
    private var database: Database? = null

    @BeforeAll
    fun startMySql9WhenEnabled() {
        if (System.getenv("MYSQL_VECTOR_RUN") == "true") {
            val started = MySQLContainer(
                DockerImageName.parse(System.getenv("MYSQL_VECTOR_IMAGE") ?: "mysql:9.0"),
            ).withDatabaseName("bluetape_vector")
                .withUsername("test")
                .withPassword("test")
                .also { it.start() }
            container = started
            database = Database.connect(
                url = started.jdbcUrl,
                driver = started.driverClassName,
                user = started.username,
                password = started.password,
            )
        }
    }

    @AfterAll
    fun stopMySql9() {
        database?.let(TransactionManager::closeAndUnregister)
        container?.stop()
    }

    @Test
    fun `published Vector API keeps table registration lazy and guards unsupported context`() {
        VectorRows.embedding.name shouldBeEqualTo "embedding"
        MysqlVectorSupport.isSupported().shouldBeFalse()

        val failure = assertFailsWith<IllegalStateException> {
            MysqlVectorSupport.requireSupported()
        }
        failure.message.orEmpty() shouldContain "active MySQL transaction"

        assertFailsWith<IllegalStateException> {
            VectorRows.embedding.mysqlCosineDistance(floatArrayOf(0f, 0f, 0f))
        }
    }

    @Test
    @OptIn(InternalApi::class)
    fun `unsupported MySQL version rejects SQL, literal, and parameter rendering`() {
        withMockDatabase(MysqlDialect(), Version(8, 4, 0)) {
            MysqlVectorSupport.isSupported().shouldBeFalse()
            assertFailsWith<IllegalStateException> { MysqlVectorSupport.requireSupported() }
            assertFailsWith<IllegalStateException> { VectorRows.embedding.columnType.sqlType() }
            assertFailsWith<IllegalStateException> {
                VectorRows.embedding.columnType.valueToString(floatArrayOf(0f, 0f, 0f))
            }
            assertFailsWith<IllegalStateException> {
                VectorRows.embedding.columnType.parameterMarker(floatArrayOf(0f, 0f, 0f))
            }
        }
    }

    @Test
    @OptIn(InternalApi::class)
    fun `unsupported dialect rejects SQL and distance expression rendering`() {
        withMockDatabase(mockk<DatabaseDialect>(), Version(9, 0, 0)) {
            MysqlVectorSupport.isSupported().shouldBeFalse()
            assertFailsWith<IllegalStateException> { VectorRows.embedding.columnType.sqlType() }
            assertFailsWith<IllegalStateException> {
                VectorRows.embedding.mysqlCosineDistance(floatArrayOf(0f, 0f, 0f))
            }
        }
    }

    @Test
    @EnabledIfEnvironmentVariable(named = "MYSQL_VECTOR_RUN", matches = "true")
    fun `MySQL 9 fixed and nullable vectors round trip through published JDBC API`() {
        withVectorTable {
            val original = floatArrayOf(0.1f, 0.2f, 0.3f)
            transaction(requireDatabase()) {
                VectorRows.insert {
                    it[id] = 1
                    it[embedding] = original
                    it[optionalEmbedding] = null
                }
            }

            transaction(requireDatabase()) {
                val row = VectorRows.selectAll().single()
                row[VectorRows.embedding] shouldBeEqualTo original
                row[VectorRows.optionalEmbedding].shouldBeNull()
            }

            val updated = floatArrayOf(0.4f, 0.5f, 0.6f)
            transaction(requireDatabase()) {
                VectorRows.update({ VectorRows.id eq 1 }) {
                    it[embedding] = updated
                } shouldBeEqualTo 1
                VectorRows.selectAll().single()[VectorRows.embedding] shouldBeEqualTo updated
            }
        }
    }

    @Test
    @EnabledIfEnvironmentVariable(named = "MYSQL_VECTOR_RUN", matches = "true")
    fun `MySQL 9 DDL and distance SQL preserve the published contract`() {
        withVectorTable {
            transaction(requireDatabase()) {
                VectorRows.embedding.columnType.sqlType() shouldBeEqualTo "VECTOR(3)"
                VectorRows.createStatement().joinToString("\n") shouldContain "VECTOR(3)"

                val queryBuilder = QueryBuilder(prepared = true)
                VectorRows.embedding
                    .mysqlCosineDistance(floatArrayOf(0.1f, 0.2f, 0.3f))
                    .toQueryBuilder(queryBuilder)
                queryBuilder.toString() shouldContain "DISTANCE("
                queryBuilder.toString() shouldContain "'COSINE'"
            }
        }
    }

    @Test
    @EnabledIfEnvironmentVariable(named = "MYSQL_VECTOR_RUN", matches = "true")
    fun `dimension mismatch is rejected before JDBC execution`() {
        withVectorTable {
            val failure = assertFailsWith<IllegalArgumentException> {
                transaction(requireDatabase()) {
                    VectorRows.insert {
                        it[id] = 2
                        it[embedding] = floatArrayOf(1f, 2f)
                    }
                }
            }
            failure.message.orEmpty() shouldContain "dimension"
        }
    }

    private fun requireDatabase(): Database = database ?: error("MYSQL_VECTOR_RUN=true is required")

    @OptIn(InternalApi::class)
    private fun withMockDatabase(dialect: DatabaseDialect, version: Version, block: () -> Unit) {
        val transaction = mockk<Transaction>()
        val database = mockk<DatabaseApi>()
        every { transaction.db } returns database
        every { transaction.transactionId } returns "vector-consumer-boundary"
        every { database.dialect } returns dialect
        every { database.version } returns version
        withThreadLocalTransaction(transaction, block)
    }

    private fun withVectorTable(block: () -> Unit) {
        val db = requireDatabase()
        transaction(db) { SchemaUtils.create(VectorRows) }
        try {
            block()
        } finally {
            transaction(db) { SchemaUtils.drop(VectorRows) }
        }
    }

    private object VectorRows : Table("mysql_vector_consumer") {
        val id = integer("id")
        val embedding = mysqlVector("embedding", 3)
        val optionalEmbedding = mysqlVector("optional_embedding", 3).nullable()

        override val primaryKey = PrimaryKey(id)
    }
}
