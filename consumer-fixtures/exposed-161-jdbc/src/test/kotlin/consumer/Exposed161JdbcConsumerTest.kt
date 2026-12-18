@file:OptIn(kotlin.uuid.ExperimentalUuidApi::class)

package consumer

import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import io.bluetape4k.exposed.core.dao.id.KotlinUuidTable
import io.bluetape4k.exposed.core.dao.id.KsuidTable
import io.bluetape4k.exposed.core.dao.id.TimebasedUUIDTable
import io.bluetape4k.exposed.dao.idValue
import io.bluetape4k.exposed.dao.id.TimebasedUUIDEntity
import io.bluetape4k.exposed.dao.id.TimebasedUUIDEntityClass
import io.bluetape4k.exposed.dao.id.TimebasedUUIDEntityID
import org.jetbrains.exposed.v1.core.eq
import org.jetbrains.exposed.v1.core.Table.UuidVersion
import org.jetbrains.exposed.v1.core.dao.id.EntityID
import org.jetbrains.exposed.v1.core.dao.id.IntIdTable
import org.jetbrains.exposed.v1.crypt.BCryptHasher
import org.jetbrains.exposed.v1.crypt.hash
import org.jetbrains.exposed.v1.crypt.hashed
import org.jetbrains.exposed.v1.dao.IntEntity
import org.jetbrains.exposed.v1.dao.IntEntityClass
import org.jetbrains.exposed.v1.dao.UuidEntity
import org.jetbrains.exposed.v1.dao.UuidEntityClass
import org.jetbrains.exposed.v1.jdbc.Database
import org.jetbrains.exposed.v1.jdbc.SchemaUtils
import org.jetbrains.exposed.v1.jdbc.insertAndGetId
import org.jetbrains.exposed.v1.jdbc.selectAll
import org.jetbrains.exposed.v1.jdbc.transactions.transaction
import org.jetbrains.exposed.v1.json.json
import org.junit.jupiter.api.Test
import java.util.UUID
import kotlin.uuid.Uuid
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class Exposed161JdbcConsumerTest {
    @Test
    fun `published Exposed 161 DAO JSON and Hasher contracts`() {
        val database = Database.connect(
            url = "jdbc:h2:mem:exposed161consumer;DB_CLOSE_DELAY=-1",
            driver = "org.h2.Driver",
        )
        val payload = Payload("quote ' slash \\\\ newline\\n OR 1=1 --")

        transaction(database) {
            SchemaUtils.create(Users)

            val created = UserEntity.new {
                name = "published-consumer"
                password = Users.password.hash("secret")
                recoveryCode = null
                this.payload = payload
            }
            created.flush()

            assertEquals(created.id.value, created.idValue)

            val row = Users.selectAll().where { Users.id eq created.id }.single()
            assertFalse(row[Users.password].encodedValue.contains("secret"))
            assertTrue(row[Users.password].matches("secret"))
            assertFalse(row[Users.password].matches("wrong"))
            assertEquals(null, row[Users.recoveryCode])
            assertEquals(payload, row[Users.payload])

            val parameterized = Users.selectAll().where { Users.payload eq payload }.single()
            assertEquals(created.id, parameterized[Users.id])
        }
    }

    @Test
    fun `published JDBC consumer keeps custom ID storage and UUID ABI contracts`() {
        val database = Database.connect(
            url = "jdbc:h2:mem:exposed161customid;DB_CLOSE_DELAY=-1",
            driver = "org.h2.Driver",
        )

        transaction(database) {
            SchemaUtils.create(KsuidRows, JavaUuidRows, KotlinUuidRows)

            val ksuidIds = List(2) { index ->
                KsuidRows.insertAndGetId { it[name] = "ksuid-$index" }.value
            }
            val javaUuidId: EntityID<UUID> = JavaUuidRows.insertAndGetId { it[name] = "java-uuid" }
            val kotlinUuidId: EntityID<Uuid> = KotlinUuidRows.insertAndGetId { it[name] = "kotlin-uuid" }

            assertEquals(
                ksuidIds.sorted(),
                KsuidRows.selectAll().orderBy(KsuidRows.id).map { it[KsuidRows.id].value },
            )
            assertEquals(
                "java-uuid",
                JavaUuidRows.selectAll().where { JavaUuidRows.id eq javaUuidId }.single()[JavaUuidRows.name],
            )
            assertEquals(
                "kotlin-uuid",
                KotlinUuidRows.selectAll().where { KotlinUuidRows.id eq kotlinUuidId }.single()[KotlinUuidRows.name],
            )

            val javaEntity = JavaUuidEntity.new { name = "java-entity" }
            assertEquals("java-entity", JavaUuidEntity.findById(javaEntity.id)?.name)

            val kotlinEntity = KotlinUuidEntity.new { name = "kotlin-entity" }
            assertEquals("kotlin-entity", KotlinUuidEntity.findById(kotlinEntity.id)?.name)
        }
    }

    @Serializable
    data class Payload(val value: String)

    object Users : IntIdTable("consumer_users") {
        val name = varchar("name", 100)
        val password = text("password").hashed(HASHER)
        val recoveryCode = varchar("recovery_code", 60).nullable().hashed(HASHER)
        val payload = json<Payload>("payload", Json.Default)
    }

    class UserEntity(id: EntityID<Int>) : IntEntity(id) {
        companion object : IntEntityClass<UserEntity>(Users)

        var name by Users.name
        var password by Users.password
        var recoveryCode by Users.recoveryCode
        var payload by Users.payload
    }

    object KsuidRows : KsuidTable("consumer_ksuid_rows") {
        val name = varchar("name", 80)
    }

    object JavaUuidRows : TimebasedUUIDTable("consumer_java_uuid_rows") {
        val name = varchar("name", 80)
    }

    class JavaUuidEntity(id: TimebasedUUIDEntityID) : TimebasedUUIDEntity(id) {
        companion object : TimebasedUUIDEntityClass<JavaUuidEntity>(JavaUuidRows)

        var name by JavaUuidRows.name
    }

    object KotlinUuidRows : KotlinUuidTable("consumer_kotlin_uuid_rows", uuidVersion = UuidVersion.V7) {
        val name = varchar("name", 80)
    }

    class KotlinUuidEntity(id: EntityID<Uuid>) : UuidEntity(id) {
        companion object : UuidEntityClass<KotlinUuidEntity>(KotlinUuidRows)

        var name by KotlinUuidRows.name
    }

    private companion object {
        private val HASHER = BCryptHasher(strength = 4)
    }
}
