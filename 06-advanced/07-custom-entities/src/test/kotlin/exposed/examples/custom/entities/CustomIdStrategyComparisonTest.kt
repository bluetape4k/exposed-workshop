@file:OptIn(kotlin.uuid.ExperimentalUuidApi::class)

package exposed.examples.custom.entities

import exposed.shared.tests.TestDB
import exposed.shared.tests.withTables
import io.bluetape4k.assertions.shouldBeEqualTo
import io.bluetape4k.exposed.core.dao.id.KotlinUuidTable
import io.bluetape4k.exposed.core.dao.id.KsuidTable
import io.bluetape4k.exposed.core.dao.id.SnowflakeIdTable
import io.bluetape4k.exposed.core.dao.id.TimebasedUUIDBase62Table
import io.bluetape4k.exposed.core.dao.id.TimebasedUUIDTable
import io.bluetape4k.exposed.core.dao.id.UlidTable
import io.bluetape4k.exposed.dao.id.TimebasedUUIDEntity
import io.bluetape4k.exposed.dao.id.TimebasedUUIDEntityClass
import io.bluetape4k.exposed.dao.id.TimebasedUUIDEntityID
import org.jetbrains.exposed.v1.core.eq
import org.jetbrains.exposed.v1.core.dao.id.EntityID
import org.jetbrains.exposed.v1.core.Table.UuidVersion
import org.jetbrains.exposed.v1.dao.UuidEntity
import org.jetbrains.exposed.v1.dao.UuidEntityClass
import org.jetbrains.exposed.v1.jdbc.insertAndGetId
import org.jetbrains.exposed.v1.jdbc.selectAll
import org.junit.jupiter.params.ParameterizedTest
import org.junit.jupiter.params.provider.MethodSource
import java.util.UUID
import kotlin.uuid.Uuid

/**
 * 커스텀 ID 전략을 실제 JDBC consumer 관점에서 비교한다.
 *
 * 생성기 자체의 세부 구현이 아니라 저장·조회·정렬과 UUID ABI 경계를 고정한다.
 */
class CustomIdStrategyComparisonTest : AbstractCustomIdTableTest() {

    @ParameterizedTest(name = "{0}")
    @MethodSource(ENABLE_DIALECTS_METHOD)
    fun `ID 전략은 생성 저장 조회와 DB 정렬을 제공한다`(testDB: TestDB) {
        withTables(
            testDB,
            KsuidRows,
            UlidRows,
            SnowflakeRows,
            TimebasedBase62Rows,
            JavaUuidRows,
            KotlinUuidRows,
        ) {
            val ksuidIds = List(3) { index ->
                KsuidRows.insertAndGetId { it[name] = "ksuid-$index" }.value
            }
            val ulidIds = List(3) { index ->
                UlidRows.insertAndGetId { it[name] = "ulid-$index" }.value
            }
            val snowflakeIds = List(3) { index ->
                SnowflakeRows.insertAndGetId { it[name] = "snowflake-$index" }.value
            }
            val base62Ids = List(3) { index ->
                TimebasedBase62Rows.insertAndGetId { it[name] = "base62-$index" }.value
            }
            val javaUuidId = JavaUuidRows.insertAndGetId { it[name] = "java-uuid" }
            val kotlinUuidId = KotlinUuidRows.insertAndGetId { it[name] = "kotlin-uuid" }

            KsuidRows.selectAll().orderBy(KsuidRows.id).map { it[KsuidRows.id].value } shouldBeEqualTo ksuidIds.sorted()
            UlidRows.selectAll().orderBy(UlidRows.id).map { it[UlidRows.id].value } shouldBeEqualTo ulidIds.sorted()
            SnowflakeRows.selectAll().orderBy(SnowflakeRows.id)
                .map { it[SnowflakeRows.id].value } shouldBeEqualTo snowflakeIds.sorted()
            TimebasedBase62Rows.selectAll().orderBy(TimebasedBase62Rows.id)
                .map { it[TimebasedBase62Rows.id].value } shouldBeEqualTo base62Ids.sorted()

            JavaUuidRows.selectAll().where { JavaUuidRows.id eq javaUuidId }.single()[JavaUuidRows.name] shouldBeEqualTo
                "java-uuid"
            KotlinUuidRows.selectAll().where { KotlinUuidRows.id eq kotlinUuidId }.single()[KotlinUuidRows.name] shouldBeEqualTo
                "kotlin-uuid"

            JavaUuidEntity.new { name = "java-entity" }.let { entity ->
                JavaUuidEntity.findById(entity.id)?.name shouldBeEqualTo "java-entity"
            }
            KotlinUuidEntity.new { name = "kotlin-entity" }.let { entity ->
                KotlinUuidEntity.findById(entity.id)?.name shouldBeEqualTo "kotlin-entity"
            }
        }
    }

    @ParameterizedTest(name = "{0}")
    @MethodSource(ENABLE_DIALECTS_METHOD)
    fun `Java UUID와 Kotlin UUID는 서로 다른 EntityID 타입을 유지한다`(testDB: TestDB) {
        withTables(testDB, JavaUuidRows, KotlinUuidRows) {
            val javaId: EntityID<UUID> = JavaUuidRows.insertAndGetId { it[name] = "java" }
            val kotlinId: EntityID<Uuid> = KotlinUuidRows.insertAndGetId { it[name] = "kotlin" }

            JavaUuidEntity.findById(javaId)?.name shouldBeEqualTo "java"
            KotlinUuidEntity.findById(kotlinId)?.name shouldBeEqualTo "kotlin"
            JavaUuidEntity::class.java.simpleName shouldBeEqualTo "JavaUuidEntity"
            KotlinUuidEntity::class.java.simpleName shouldBeEqualTo "KotlinUuidEntity"
        }
    }

    object KsuidRows : KsuidTable("consumer_ksuid_rows") {
        val name = varchar("name", 80)
    }

    object UlidRows : UlidTable("consumer_ulid_rows") {
        val name = varchar("name", 80)
    }

    object SnowflakeRows : SnowflakeIdTable("consumer_snowflake_rows") {
        val name = varchar("name", 80)
    }

    object TimebasedBase62Rows : TimebasedUUIDBase62Table("consumer_timebased_base62_rows") {
        val name = varchar("name", 80)
    }

    object JavaUuidRows : TimebasedUUIDTable("consumer_java_uuid_rows") {
        val name = varchar("name", 80)
    }

    class JavaUuidEntity(id: TimebasedUUIDEntityID) : TimebasedUUIDEntity(id) {
        companion object: TimebasedUUIDEntityClass<JavaUuidEntity>(JavaUuidRows)

        var name by JavaUuidRows.name
    }

    object KotlinUuidRows : KotlinUuidTable("consumer_kotlin_uuid_rows", uuidVersion = UuidVersion.V7) {
        val name = varchar("name", 80)
    }

    class KotlinUuidEntity(id: EntityID<Uuid>) : UuidEntity(id) {
        companion object: UuidEntityClass<KotlinUuidEntity>(KotlinUuidRows)

        var name by KotlinUuidRows.name
    }
}
