import groovy.json.JsonOutput
import groovy.json.JsonSlurper
import org.gradle.api.artifacts.component.ComponentIdentifier
import org.gradle.api.artifacts.component.ModuleComponentIdentifier
import org.gradle.api.artifacts.component.ProjectComponentIdentifier
import org.gradle.api.artifacts.result.ResolvedDependencyResult
import org.gradle.api.artifacts.result.ResolvedArtifactResult
import org.gradle.api.artifacts.result.UnresolvedDependencyResult
import java.security.MessageDigest
import java.util.Locale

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
    implementation(platform("io.github.bluetape4k.exposed:bluetape4k-exposed-bom:2.2.0-SNAPSHOT"))
    implementation("io.github.bluetape4k.exposed:bluetape4k-exposed-dao:2.2.0-SNAPSHOT")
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

val forbiddenModules = setOf(
    "org.jetbrains.exposed:exposed-r2dbc",
    "org.jetbrains.exposed:exposed-dao-r2dbc",
    "org.jetbrains.exposed:exposed-migration-r2dbc",
    "org.jetbrains.exposed:exposed-migration-jdbc",
    "io.github.bluetape4k.exposed:bluetape4k-exposed-r2dbc-dao",
    "io.r2dbc:r2dbc-spi",
    "io.r2dbc:r2dbc-pool",
    "io.r2dbc:r2dbc-h2",
    "org.postgresql:r2dbc-postgresql",
    "org.mariadb:r2dbc-mariadb",
    "io.asyncer:r2dbc-mysql",
)

fun sha256(file: java.io.File): String {
    val digest = MessageDigest.getInstance("SHA-256")
    file.inputStream().buffered().use { input ->
        val buffer = ByteArray(64 * 1024)
        var total = 0L
        while (true) {
            val count = input.read(buffer)
            if (count < 0) break
            total += count
            check(total <= 64L * 1024 * 1024) { "artifact exceeds byte limit: ${file.name}" }
            digest.update(buffer, 0, count)
        }
    }
    return digest.digest().joinToString("") { byte -> "%02x".format(Locale.ROOT, byte) }
}

fun ComponentIdentifier.toPublishedCoordinate(): String = when (this) {
    is ModuleComponentIdentifier -> "$group:$module:$version"
    is ProjectComponentIdentifier -> error("non-root project components are forbidden: $displayName")
    else -> error("unsupported component identifier: $displayName")
}

fun org.gradle.api.artifacts.result.ResolvedComponentResult.toEdgeFrom(): String = when (val id = id) {
    is ProjectComponentIdentifier -> {
        check(id.buildTreePath == project.buildTreePath && id.projectPath == project.path) {
            "non-root project components are forbidden: ${id.displayName}"
        }
        "consumer-root"
    }
    is ModuleComponentIdentifier -> id.toPublishedCoordinate()
    else -> error("unsupported dependency-edge source: ${id.displayName}")
}

tasks.register("writeResolvedGraph") {
    doLast {
        val resolutionResult = configurations.testRuntimeClasspath.get().incoming.resolutionResult
        val componentCoordinates = resolutionResult.allComponents
            .map { component ->
                when (val id = component.id) {
                    is ProjectComponentIdentifier -> {
                        check(id.buildTreePath == project.buildTreePath && id.projectPath == project.path) {
                            "non-root project components are forbidden: ${id.displayName}"
                        }
                        null
                    }
                    is ModuleComponentIdentifier -> id.toPublishedCoordinate()
                    else -> error("unsupported component identifier: ${id.displayName}")
                }
            }
            .filterNotNull()
            .toSortedSet()
        val unresolved = resolutionResult.allDependencies.filterIsInstance<UnresolvedDependencyResult>()
        check(unresolved.isEmpty()) {
            "unresolved dependency edges: ${unresolved.map { it.requested.displayName }}"
        }
        val edges = resolutionResult.allDependencies
            .filterIsInstance<ResolvedDependencyResult>()
            .map { dependency ->
                val selected = dependency.selected.id as? ModuleComponentIdentifier
                    ?: error("unsupported dependency-edge target: ${dependency.selected.id.displayName}")
                JsonOutput.toJson(
                    listOf(
                        dependency.from.toEdgeFrom(),
                        dependency.requested.displayName,
                        selected.toPublishedCoordinate(),
                    ),
                )
            }
            .toSortedSet()
        val output = layout.buildDirectory.file("verification/resolved-dependency-graph.json").get().asFile
        output.parentFile.mkdirs()
        output.writeText(
            JsonOutput.prettyPrint(
                JsonOutput.toJson(
                    mapOf(
                        "schemaVersion" to 1,
                        "configuration" to "testRuntimeClasspath",
                        "coordinates" to componentCoordinates,
                        "edges" to edges,
                    ),
                ),
            ),
        )
        println("RESOLVED_GRAPH_WRITTEN:${output.absolutePath}")
    }
}

tasks.register("writeResolvedSnapshotArtifacts") {
    doLast {
        val artifacts = configurations.testRuntimeClasspath.get().incoming.artifacts.artifacts
            .filterIsInstance<ResolvedArtifactResult>()
            .mapNotNull { artifact ->
                val component = artifact.id.componentIdentifier as? ModuleComponentIdentifier ?: return@mapNotNull null
                if (!component.group.startsWith("io.github.bluetape4k")) return@mapNotNull null
                val extension = artifact.variant.attributes.getAttribute(org.gradle.api.attributes.LibraryElements.LIBRARY_ELEMENTS_ATTRIBUTE)
                    ?.name?.let { value -> if (value == "jar") "jar" else value }
                    ?: artifact.file.extension
                check(extension in setOf("jar", "module", "pom")) { "unsupported snapshot artifact: ${artifact.file.name}" }
                mapOf(
                    "group" to component.group,
                    "artifact" to component.module,
                    "baseVersion" to component.version,
                    "extension" to extension,
                    "classifier" to "",
                    "fileName" to artifact.file.name,
                    "configuredRepositoryUrl" to "https://central.sonatype.com/repository/maven-snapshots/",
                    "configuredArtifactUrl" to "https://central.sonatype.com/repository/maven-snapshots/" +
                        "${component.group.replace('.', '/')}/${component.module}/${component.version}/${artifact.file.name}",
                    "expectedPath" to "/repository/maven-snapshots/${component.group.replace('.', '/')}/${component.module}/${component.version}/${artifact.file.name}",
                    "redirectChain" to listOf(
                        mapOf(
                            "scheme" to "https",
                            "host" to "central.sonatype.com",
                            "path" to "/repository/maven-snapshots/${component.group.replace('.', '/')}/${component.module}/${component.version}/${artifact.file.name}",
                        ),
                    ),
                    "sha256" to sha256(artifact.file),
                )
            }
            .distinctBy { "${it["group"]}:${it["artifact"]}:${it["extension"]}:${it["classifier"]}" }
            .sortedWith(compareBy({ it["group"].toString() }, { it["artifact"].toString() }, { it["fileName"].toString() }))
        check(artifacts.isNotEmpty()) { "no Bluetape snapshot artifacts were resolved" }
        val output = layout.buildDirectory.file("verification/resolved-snapshot-artifacts.json").get().asFile
        output.parentFile.mkdirs()
        output.writeText(
            JsonOutput.prettyPrint(JsonOutput.toJson(mapOf("schemaVersion" to 1, "artifacts" to artifacts))),
        )
        println("RESOLVED_SNAPSHOT_ARTIFACTS_WRITTEN:${output.absolutePath}")
    }
}

tasks.register("assertPublishedGraph") {
    doLast {
        val resolutionResult = configurations.testRuntimeClasspath.get().incoming.resolutionResult
        val coordinates = resolutionResult.allComponents
            .map { component ->
                when (val id = component.id) {
                    is ProjectComponentIdentifier -> {
                        check(id.buildTreePath == project.buildTreePath && id.projectPath == project.path) {
                            "non-root project components are forbidden: ${id.displayName}"
                        }
                        null
                    }
                    is ModuleComponentIdentifier -> id.toPublishedCoordinate()
                    else -> error("unsupported component identifier: ${id.displayName}")
                }
            }
            .filterNotNull()
            .toSet()
        val required = setOf(
            "org.jetbrains.exposed:exposed-core:1.6.1",
            "org.jetbrains.exposed:exposed-crypt:1.6.1",
            "org.jetbrains.exposed:exposed-dao:1.6.1",
            "org.jetbrains.exposed:exposed-json:1.6.1",
            "org.jetbrains.exposed:exposed-jdbc:1.6.1",
            "io.github.bluetape4k.exposed:bluetape4k-exposed-bom:2.2.0-SNAPSHOT",
            "io.github.bluetape4k.exposed:bluetape4k-exposed-dao:2.2.0-SNAPSHOT",
        )
        check(required.all { it in coordinates }) {
            "required published coordinates missing: ${required - coordinates}"
        }
        val forbidden = coordinates.filter { coordinate ->
            val module = coordinate.substringBeforeLast(":")
            module in forbiddenModules
        }
        check(forbidden.isEmpty()) { "forbidden JDBC/R2DBC coordinates selected: $forbidden" }

        val unresolved = resolutionResult.allDependencies.filterIsInstance<UnresolvedDependencyResult>()
        check(unresolved.isEmpty()) {
            "unresolved dependency edges: ${unresolved.map { it.requested.displayName }}"
        }
        val closureFile = layout.projectDirectory.file("scripts/approved-dependency-closure.json").asFile
        check(closureFile.isFile) { "approved dependency closure is missing: ${closureFile.path}" }
        val closure = JsonSlurper().parse(closureFile) as Map<*, *>
        val approvedCoordinates = (closure["coordinates"] as List<*>).map { it.toString() }.toSet()
        check(coordinates == approvedCoordinates) {
            "selected dependency components differ from approved closure: selected=$coordinates approved=$approvedCoordinates"
        }
        val selectedEdges = resolutionResult.allDependencies
            .filterIsInstance<ResolvedDependencyResult>()
            .map { dependency ->
                val selected = dependency.selected.id as? ModuleComponentIdentifier
                    ?: error("unsupported dependency-edge target: ${dependency.selected.id.displayName}")
                JsonOutput.toJson(
                    listOf(
                        dependency.from.toEdgeFrom(),
                        dependency.requested.displayName,
                        selected.toPublishedCoordinate(),
                    ),
                )
            }
            .toSortedSet()
        val approvedEdges = (closure["edges"] as List<*>).map { it.toString() }.toSortedSet()
        check(selectedEdges == approvedEdges) {
            "selected dependency edges differ from approved closure"
        }
        println("PUBLISHED_GRAPH_OK:${coordinates.sorted().joinToString(",")}")
    }
}
