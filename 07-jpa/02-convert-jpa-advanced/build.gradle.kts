configurations {
    testImplementation.get().extendsFrom(compileOnly.get(), runtimeOnly.get())
}

dependencies {

    testImplementation(project(":exposed-shared-tests"))

    // #293은 published VersionedAuditableEntity가 포함된 2.2 개발 BOM만 이 consumer에 적용한다.
    testImplementation(platform("io.github.bluetape4k.exposed:bluetape4k-exposed-bom:2.2.0-SNAPSHOT"))
    testImplementation("io.github.bluetape4k.exposed:bluetape4k-exposed-core:2.2.0-SNAPSHOT")
    testImplementation("io.github.bluetape4k.exposed:bluetape4k-exposed-dao:2.2.0-SNAPSHOT")

    testImplementation(libs.jetbrains.exposed.core)
    testImplementation(libs.jetbrains.exposed.jdbc)
    testImplementation(libs.jetbrains.exposed.dao)
    testImplementation(libs.jetbrains.exposed.java.time)

    testImplementation(libs.bluetape4k.junit5)

    testRuntimeOnly(libs.h2.v2)
    testRuntimeOnly(libs.mariadb.java.client)
    testRuntimeOnly(libs.mysql.connector.j)
    testRuntimeOnly(libs.postgresql.driver)
    testImplementation(libs.pgjdbc.ng)

    testImplementation(libs.bluetape4k.testcontainers)
    testImplementation(libs.testcontainers)
    testImplementation(libs.testcontainers.mariadb)
    testImplementation(libs.testcontainers.mysql)
    testImplementation(libs.testcontainers.postgresql)

    // 코루틴 기반 트랜잭션 예제를 위한 의존성
    testImplementation(libs.bluetape4k.coroutines)
    testImplementation(libs.kotlinx.coroutines.core)
    testImplementation(libs.kotlinx.coroutines.test)
}
