package consumer

import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import io.bluetape4k.exposed.dao.idValue
import org.jetbrains.exposed.v1.core.eq
import org.jetbrains.exposed.v1.core.dao.id.EntityID
import org.jetbrains.exposed.v1.core.dao.id.IntIdTable
import org.jetbrains.exposed.v1.crypt.BCryptHasher
import org.jetbrains.exposed.v1.crypt.hash
import org.jetbrains.exposed.v1.crypt.hashed
import org.jetbrains.exposed.v1.dao.IntEntity
import org.jetbrains.exposed.v1.dao.IntEntityClass
import org.jetbrains.exposed.v1.jdbc.Database
import org.jetbrains.exposed.v1.jdbc.SchemaUtils
import org.jetbrains.exposed.v1.jdbc.selectAll
import org.jetbrains.exposed.v1.jdbc.transactions.transaction
import org.jetbrains.exposed.v1.json.json
import org.junit.jupiter.api.Test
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

    private companion object {
        private val HASHER = BCryptHasher(strength = 4)
    }
}
