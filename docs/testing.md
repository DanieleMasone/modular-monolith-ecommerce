# Testing

The test suite is split by risk and feedback speed.

## Unit Tests

Fast unit tests cover domain and use-case behavior:

- product stock reservation
- insufficient stock behavior
- invalid order placement
- idempotent order placement replay and conflict handling
- order event publication
- payment listener delegation
- payment attempt creation and duplicate event handling

MapStruct mappers are exercised through API integration tests while their generated implementations are validated by compilation.

Unit tests use small hand-written fakes for application-service collaborators. That keeps the behavior explicit and avoids bytecode-agent warnings for simple interaction tests.

Run:

```bash
./mvnw test
```

## Architecture Tests

`ArchitectureRulesTest` in `ecommerce-app` imports the production packages across the Maven reactor. Run the architecture suite from the repository root with Java 21.

```bash
./mvnw -pl ecommerce-app -am -Dtest=ArchitectureRulesTest -Dsurefire.failIfNoSpecifiedTests=false test
```

The upstream modules supply compiled classes. Check that Surefire reports `ArchitectureRulesTest` in `ecommerce-app`. The full verification command remains `./mvnw clean verify`.

Enterprise Architecture Rules 0.1.0 uses the existing ArchUnit 1.5.1 engine through `@ArchTest`. The dependency is test-scoped in `ecommerce-app`. Its module rule checks the [business contracts](/modular-monolith-ecommerce/docs/architecture.html) and reports missing package selectors when a module or API drops out of the import. A matching class proves package presence only. A partial import can still omit a violating class.

The native checks retain their broader package patterns, including targets outside the four-module scope. They also check bootstrap annotations and the listener's dependency on the specific event type.

Rules include:

- domain packages must not depend on REST or infrastructure packages
- domain packages must not depend on Spring
- `orders` must not depend on `payment`
- `orders` and `payment` must not depend on catalog persistence
- payment must depend on the `OrderPlacedEvent` contract

## Integration and API Tests

`EcommerceApplicationIT` uses Testcontainers for PostgreSQL and Redis. It verifies:

- Flyway migration and seed data
- product list and detail read model endpoints
- OpenAPI document endpoint
- Redis-backed catalog query cache
- successful order placement
- idempotent order placement retry behavior
- stock reservation persistence
- `OrderPlacedEvent` triggering payment handling
- invalid quantity API response
- malformed JSON, unsupported media type, and unsupported method responses
- unknown product API response
- unknown product detail API response
- unknown order and payment lookup responses
- insufficient stock API response
- catalog cache eviction after stock reservation

Run the full suite:

```bash
./mvnw clean verify
```

Docker must be available for Testcontainers. The test class is marked with `disabledWithoutDocker = true` so local environments without Docker can still run the rest of the suite. A local `./mvnw clean verify` run without Docker is useful, but it is not a full integration-test signal.

`./mvnw clean verify` also generates the aggregate JaCoCo report through the build-only `coverage-report` module:

```txt
coverage-report/target/site/jacoco-aggregate/index.html
```

Generate human-readable Surefire and Failsafe HTML reports after tests have run:

```bash
./mvnw surefire-report:report-only surefire-report:failsafe-report-only
```

CI publishes those generated reports to:

- `/coverage/`
- `/test-report/`

On Windows, run the full suite with Docker Desktop started, the WSL 2 based engine enabled, and Docker set to Linux containers. `docker version` should show a server section before Maven is expected to run Testcontainers.

## CI

The main CI workflow runs `./mvnw clean verify` on pushes to `master` and pull requests. GitHub-hosted Linux runners provide Docker, so Testcontainers integration tests run there.

The unified CI workflow also builds documentation on `master`. It generates aggregate JavaDoc, starts PostgreSQL and Redis with Docker Compose, runs the `generate-openapi` Maven profile, and publishes Markdown docs, JavaDoc, a static Swagger UI page, and OpenAPI JSON to GitHub Pages.
