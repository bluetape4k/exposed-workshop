plugins {
    kotlin("jvm")
    kotlin("plugin.serialization")
}

group = "consumer.fixture"
version = "1.0.0"

java {
    toolchain {
        languageVersion.set(JavaLanguageVersion.of(25))
    }
}

kotlin {
    jvmToolchain(25)
    compilerOptions {
        freeCompilerArgs.addAll(
            "-Xjsr305=strict",
            "-jvm-default=enable",
        )
    }
}

dependencies {
    implementation(platform("org.jetbrains.exposed:exposed-bom:1.6.1"))
    implementation("org.jetbrains.exposed:exposed-core")
    implementation("org.jetbrains.exposed:exposed-crypt")
    implementation("org.jetbrains.exposed:exposed-dao")
    implementation("org.jetbrains.exposed:exposed-json")
    implementation("org.jetbrains.exposed:exposed-jdbc")

    implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.11.0")

    testImplementation(kotlin("test"))
    testImplementation(platform("org.junit:junit-bom:6.0.3"))
    testImplementation("org.junit.jupiter:junit-jupiter")
    testRuntimeOnly("org.junit.platform:junit-platform-launcher")
    testRuntimeOnly("com.h2database:h2:2.5.250")
    testRuntimeOnly("org.slf4j:slf4j-simple:2.0.18")
}

tasks.test {
    useJUnitPlatform()
    testLogging {
        events("failed")
        showStandardStreams = true
    }
}

tasks.register("assertPublishedGraph") {
    doLast {
        val coordinates = configurations.testRuntimeClasspath.get().incoming.resolutionResult.allComponents
            .mapNotNull { it.moduleVersion }
            .map { "${it.group}:${it.name}:${it.version}" }
            .toSet()
        val required = setOf(
            "org.jetbrains.exposed:exposed-core:1.6.1",
            "org.jetbrains.exposed:exposed-crypt:1.6.1",
            "org.jetbrains.exposed:exposed-dao:1.6.1",
            "org.jetbrains.exposed:exposed-json:1.6.1",
            "org.jetbrains.exposed:exposed-jdbc:1.6.1",
        )
        val forbiddenModules = setOf(
            "org.jetbrains.exposed:exposed-r2dbc",
            "org.jetbrains.exposed:exposed-dao-r2dbc",
            "org.jetbrains.exposed:exposed-migration-r2dbc",
            "org.jetbrains.exposed:exposed-migration-jdbc",
            "io.r2dbc:r2dbc-spi",
            "io.r2dbc:r2dbc-pool",
            "io.r2dbc:r2dbc-h2",
            "org.postgresql:r2dbc-postgresql",
            "org.mariadb:r2dbc-mariadb",
            "io.asyncer:r2dbc-mysql",
        )
        check(required.all { it in coordinates }) {
            "required published coordinates missing: ${required - coordinates}"
        }
        val forbidden = coordinates.filter { coordinate ->
            val module = coordinate.substringBeforeLast(":")
            module in forbiddenModules
        }
        check(forbidden.isEmpty()) { "forbidden JDBC/R2DBC coordinates selected: $forbidden" }
        println("PUBLISHED_GRAPH_OK:${coordinates.sorted().joinToString(",")}")
    }
}
