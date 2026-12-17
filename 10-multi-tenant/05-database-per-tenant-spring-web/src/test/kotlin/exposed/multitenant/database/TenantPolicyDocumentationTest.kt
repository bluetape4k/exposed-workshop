package exposed.multitenant.database

import io.bluetape4k.assertions.shouldContain
import org.junit.jupiter.api.Test
import java.nio.file.Files
import java.nio.file.Path

class TenantPolicyDocumentationTest {

    @Test
    fun `english and korean readmes document the same jdbc and r2dbc policy boundary`() {
        val module = generateSequence(Path.of(System.getProperty("user.dir"))) { it.parent }
            .map { it.resolve("10-multi-tenant/05-database-per-tenant-spring-web") }
            .first { Files.isDirectory(it) }
        val english = Files.readString(module.resolve("README.md"))
        val korean = Files.readString(module.resolve("README.ko.md"))

        listOf(english, korean).forEach { readme ->
            readme shouldContain "https://github.com/bluetape4k/exposed-r2dbc-workshop/issues/249"
            readme shouldContain "10-multi-tenant/04-connection-factory-per-tenant-spring-webflux"
            readme shouldContain "TenantJdbcResourceRegistry.databaseFor"
            readme shouldContain "transaction(database"
            readme shouldContain "./gradlew :05-database-per-tenant-spring-web:test"
        }

        english shouldContain "R2DBC counterpart"
        english shouldContain "No default datasource"
        english shouldContain "ownership"
        korean shouldContain "R2DBC 대응 예제"
        korean shouldContain "기본 datasource가 없습니다"
        korean shouldContain "소유"
    }
}
