# 07 JPA Migration: 고급 전환 (02-convert-jpa-advanced)

[English](./README.md) | 한국어

조인, 서브쿼리, 상속 테이블, 재귀 트리, 감사 타임스탬프, CTE, 낙관적 잠금처럼 전환 리스크가 큰 JPA 기능을 Exposed로 옮기는 모듈입니다. 테스트는 Exposed 스키마와 쿼리 모양을 직접 보여 주므로, JPA 런타임 동작에 기대지 않고 각 대체 방식을 검토할 수 있습니다.

## 학습 목표

- 고급 매핑/쿼리의 Exposed 치환 전략을 익힌다.
- 낙관적 잠금/감사 필드 전환 시 주의점을 이해한다.
- 회귀 테스트와 성능 계측 기준을 수립한다.

## 선수 지식

- [`../01-convert-jpa-basic/README.md`](../01-convert-jpa-basic/README.md)

## 상속 매핑 전략 비교표

| 전략              | JPA 설정                          | 테이블 수 | Exposed 구현 방식                              | 장점                     | 단점                      |
|-----------------|---------------------------------|-------|--------------------------------------------|------------------------|-------------------------|
| Single Table    | `@Inheritance(SINGLE_TABLE)`    | 1     | 단일 `IntIdTable` + `dtype` 컬럼 + nullable 컬럼 | 조인 없이 빠른 조회            | 많은 nullable 컬럼, 테이블 비대화 |
| Joined Table    | `@Inheritance(JOINED)`          | 1+n   | 부모 `IntIdTable` + 자식 `IdTable` (FK=PK)     | 정규화된 스키마, 컬럼 비대화 없음    | 조인 필요, 삽입 시 여러 테이블 기록   |
| Table Per Class | `@Inheritance(TABLE_PER_CLASS)` | n     | 독립 `IntIdTable` 각각 정의                      | 각 테이블 독립성, 조인 없는 단일 조회 | 공통 쿼리 어려움, 스키마 중복       |

## 상속 전략별 Exposed 구현 패턴

### Single Table Inheritance

```kotlin
// 한 테이블에 dtype 컬럼으로 서브타입 구분
object BillingTable : IntIdTable("billing") {
    val owner    = varchar("owner", 64).index()
    val swift    = varchar("swift", 16)
    val dtype    = enumerationByName<BillingType>("dtype", 32).default(BillingType.UNKNOWN)

    // CreditCard 전용 컬럼 (nullable)
    val cardNumber  = varchar("card_number", 24).nullable()
    val expMonth    = integer("exp_month").nullable()
    val expYear     = integer("exp_year").nullable()

    // BankAccount 전용 컬럼 (nullable)
    val accountNumber = varchar("account_number", 255).nullable()
    val bankName      = varchar("bank_name", 255).nullable()
}

// 서브타입 조회
BillingTable.selectAll()
    .where { BillingTable.dtype eq BillingType.CREDIT_CARD }
```

### Joined Table Inheritance

```kotlin
// 부모 테이블
object PersonTable : IntIdTable("joined_person") {
    val name = varchar("person_name", 128)
    val ssn  = varchar("ssn", 128)
    init { uniqueIndex(name, ssn) }
}

// 자식 테이블 — PK = FK to PersonTable
object EmployeeTable : IdTable<Int>("joined_employee") {
    override val id: Column<EntityID<Int>> = reference("id", PersonTable, onDelete = CASCADE)
    val empNo   = varchar("emp_no", 128)
    val empTitle = varchar("emp_title", 128)
    val managerId = reference("manager_id", EmployeeTable).nullable()  // self-reference
}

// 조회 시 JOIN 필요
(PersonTable innerJoin EmployeeTable)
    .selectAll()
    .where { PersonTable.name eq "John" }
```

### Table Per Class Inheritance

```kotlin
// 각 서브타입마다 독립 테이블 (공통 컬럼 반복)
object CreditCardTable : IntIdTable("credit_card") {
    val owner      = varchar("owner", 64)
    val cardNumber = varchar("card_number", 24)
    val expMonth   = integer("exp_month")
}

object BankAccountTable : IntIdTable("bank_account") {
    val owner         = varchar("owner", 64)
    val accountNumber = varchar("account_number", 255)
}

// UNION으로 전체 조회
CreditCardTable.selectAll()
    .union(BankAccountTable.selectAll())
```

## 상속 전략 다이어그램

![Inheritance Strategy diagram](../../docs/images/readme-diagrams/07-jpa-02-convert-jpa-advanced-class-01.png)

## 도메인 ERD

### Single Table Inheritance ERD

![Single Table Inheritance ERD diagram](../../docs/images/readme-diagrams/07-jpa-02-convert-jpa-advanced-erd-02.png)

### Joined Table Inheritance ERD

![Joined Table Inheritance ERD diagram](../../docs/images/readme-diagrams/07-jpa-02-convert-jpa-advanced-erd-03.png)

### Table Per Class Inheritance ERD

![Table Per Class Inheritance ERD diagram](../../docs/images/readme-diagrams/07-jpa-02-convert-jpa-advanced-erd-04.png)

### TreeNode ERD (자기 참조 트리 구조)

![TreeNode ERD ( ) diagram](../../docs/images/readme-diagrams/07-jpa-02-convert-jpa-advanced-erd-05.png)

### 트리 구조 계층 예시

![02 convert jpa advanced Architecture 6 diagram](../../docs/images/readme-diagrams/07-jpa-02-convert-jpa-advanced-architecture-06.png)

## 상속 전략 비교 다이어그램

![Inheritance Strategy Comparison diagram](../../docs/images/readme-diagrams/07-jpa-02-convert-jpa-advanced-class-07.png)

## 고급 기능 JPA ↔ Exposed 변환 대비표

| 기능             | JPA 구현                                       | Exposed 구현                                          |
|----------------|----------------------------------------------|-----------------------------------------------------|
| Auditable 생성일  | `@CreatedDate` + `@EntityListeners`          | `EntityHook.subscribe` 또는 `by Delegates.observable` |
| Auditable 수정일  | `@LastModifiedDate` + `@EntityListeners`     | `EntityHook` `EntityChangeType.Updated` 구독          |
| 낙관적 잠금         | `@Version val version: Int`                  | `VersionedAuditableEntity` + 원자적 단건 `flush()`; 저장된 Entity의 batch flush는 지원하지 않음 |
| 서브쿼리           | JPQL `SELECT x FROM X x WHERE x.id IN (...)` | `inSubQuery` / `exists`                             |
| 셀프 조인 (트리)     | `@ManyToOne self` + CTE                      | `alias()` + 재귀 CTE (`WITH RECURSIVE`)               |
| Full JOIN      | `JOIN FETCH` (INNER/LEFT 만 지원)               | `fullJoin` / `crossJoin`                            |
| Covering Index | `@Index(columnList="...")` 힌트                | `addIndex(customIndexName, col1, col2)`             |

## 예제 지도

소스 위치: `src/test/kotlin/exposed/examples/jpa`

| 디렉터리               | 파일                                                                                                         | 설명                              |
|--------------------|------------------------------------------------------------------------------------------------------------|---------------------------------|
| `ex01_joins`       | `Ex01_Simple_Join.kt` ~ `Ex07_Misc_Join.kt`                                                                | INNER/FULL/LEFT/RIGHT/SELF JOIN |
| `ex02_subquery`    | `Ex01_SubQuery.kt`                                                                                         | 상관 서브쿼리, EXISTS                 |
| `ex03_inheritance` | `Ex01_SingleTable_Inheritance.kt`, `Ex02_Joined_Table_Inheritance.kt`, `Ex03_TablePerClass_Inheritance.kt` | 상속 전략 3가지                       |
| `ex04_tree`        | `Ex01_TreeNode.kt`, `TreeNodeSchema.kt`                                                                    | Self-Reference + CTE            |
| `ex05_auditable`   | `Ex01_AuditableEntity.kt`, `AuditableEntity.kt`                                                            | 생성/수정 타임스탬프 자동 관리               |
| `ex06_cte`         | `Ex01_CTE.kt`                                                                                              | CTE (Common Table Expression)   |
| `ex07_version`     | `Ex01_Version.kt`                                                                                          | version·감사 필드를 포함한 DAO 낙관적 잠금 |

위 다이어그램은 예전 소스 트리 ERD 스크린샷을 대체합니다. 각 JPA 기능에서 대응하는 Exposed 테스트로 이동할 때 예제 지도와 함께 사용하세요.

## DAO Entity 낙관적 잠금

Exposed DAO는 `version` 컬럼만 보고 JPA의 `@Version` 계약을 자동으로
추론하지 않습니다. 이 예제는 `2.2.0-SNAPSHOT` 개발 BOM의
`bluetape4k-exposed-dao` 배포 API를 소비하고 테이블을
`VersionedAuditableEntity`에 연결합니다. 저장된 Entity의 `flush()`는 Entity
식별자와 기대 version을 함께 조건으로 사용하는 단일 조건부 UPDATE를
실행합니다. 성공한 SQL 한 문장에서 업무 필드, 다음 version,
`updatedBy`, 데이터베이스가 결정하는 `updatedAt`을 함께 기록합니다.

두 Entity 인스턴스가 version 0을 읽어도 단건 `flush()`는 하나만 성공합니다.
오래된 Entity의 flush는 `OptimisticLockConflictException`을 던지며, 오래된
쓰기로 데이터베이스 행과 승자의 감사 값이 바뀌지 않습니다. 실패한 Entity의
pending write는 남아 있으므로 호출자가 명시적으로 `refresh()`한 뒤 재시도할
수 있습니다. 변경이 없는 flush는 `false`를 반환하고, 저장된 Entity는 각
행의 version 조건을 담을 수 없는 `flushCache()` batch 모드를 사용할 수
없습니다. 트랜잭션, rollback, 재시도 정책은 애플리케이션이 소유합니다.
[issue #293](https://github.com/bluetape4k/exposed-workshop/issues/293)와
production 계약 [bluetape4k-exposed#1013](https://github.com/bluetape4k/bluetape4k-exposed/issues/1013)을
참고하세요.
이 모듈은 해당 test configuration에서만 snapshot BOM과 published core/DAO
좌표를 고정하며, workshop 전체의 안정 catalog는 변경하지 않습니다.

## 실행 방법

```bash
./gradlew :02-convert-jpa-advanced:test
./gradlew :02-convert-jpa-advanced:test --tests 'exposed.examples.jpa.ex07_version.Ex01_Version' -PuseFastDB=true
```

첫 번째 명령은 모듈에서 활성화한 dialect matrix를 실행합니다. 두 번째
명령은 빠른 피드백을 위한 H2 전용 consumer 검사입니다.

## 실습 체크리스트

- 복합 조회/정렬/페이징 쿼리의 동등성 확인
- `ex07_version`에서 오래된 version 충돌의 원자성, 감사 필드 보존, 명시적
  `refresh()`/재시도 정책을 검증
- 변경 없는 `flush()`와 저장된 Entity의 `flushCache()` batch 거부를 API
  경계로 취급하고 JPA식 자동 재시도를 가정하지 않기

## 성능·안정성 체크포인트

- 지연 로딩 전제 코드를 제거해 런타임 오류 방지
- 인덱스/쿼리 플랜 회귀를 CI 지표로 추적

## 복잡한 시나리오

### 상속 전략 3가지

| JPA 전략 | Exposed 구현 파일 |
|---|---|
| `@Inheritance(SINGLE_TABLE)` | [`ex03_inheritance/Ex01_SingleTable_Inheritance.kt`](src/test/kotlin/exposed/examples/jpa/ex03_inheritance/Ex01_SingleTable_Inheritance.kt) |
| `@Inheritance(JOINED)` | [`ex03_inheritance/Ex02_Joined_Table_Inheritance.kt`](src/test/kotlin/exposed/examples/jpa/ex03_inheritance/Ex02_Joined_Table_Inheritance.kt) |
| `@Inheritance(TABLE_PER_CLASS)` | [`ex03_inheritance/Ex03_TablePerClass_Inheritance.kt`](src/test/kotlin/exposed/examples/jpa/ex03_inheritance/Ex03_TablePerClass_Inheritance.kt) |

### 서브쿼리 패턴

- 상관 서브쿼리 / EXISTS 서브쿼리: [`ex02_subquery/Ex01_SubQuery.kt`](src/test/kotlin/exposed/examples/jpa/ex02_subquery/Ex01_SubQuery.kt)

### CTE (Common Table Expression)

- Exposed CTE API 전환: [`ex04_tree/Ex01_TreeNode.kt`](src/test/kotlin/exposed/examples/jpa/ex04_tree/Ex01_TreeNode.kt)

### 감사(Audit) 및 낙관적 잠금

- `@CreatedDate/@LastModifiedDate`: [`ex05_auditable/Ex01_AuditableEntity.kt`](src/test/kotlin/exposed/examples/jpa/ex05_auditable/Ex01_AuditableEntity.kt)
- `@Version` 낙관적 잠금: [`ex07_version/Ex01_Version.kt`](src/test/kotlin/exposed/examples/jpa/ex07_version/Ex01_Version.kt)

## 다음 챕터

- [`../../08-coroutines/README.md`](../../08-coroutines/README.md)
