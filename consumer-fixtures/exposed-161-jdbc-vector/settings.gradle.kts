import org.gradle.api.initialization.resolve.RepositoriesMode

pluginManagement {
    repositories {
        mavenCentral()
    }
    plugins {
        id("org.jetbrains.kotlin.jvm") version "2.4.0"
        id("org.jetbrains.kotlin.plugin.serialization") version "2.4.0"
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        maven {
            name = "mavenCentral"
            url = uri("https://repo.maven.apache.org/maven2")
            metadataSources {
                gradleMetadata()
                mavenPom()
                artifact()
            }
        }
        exclusiveContent {
            forRepository {
                maven {
                    name = "centralSnapshots"
                    url = uri("https://central.sonatype.com/repository/maven-snapshots/")
                    metadataSources {
                        gradleMetadata()
                        mavenPom()
                    }
                }
            }
            filter {
                includeGroup("io.github.bluetape4k")
                includeGroup("io.github.bluetape4k.exposed")
            }
        }
    }
}

rootProject.name = "exposed-161-jdbc-vector-consumer"
