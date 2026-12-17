package com.dmasone.identity.ecommerceapp.architecture;

import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.classes;
import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noClasses;
import static io.github.danielemasone.archrules.PackageSelector.required;

import com.tngtech.archunit.core.importer.ImportOption.DoNotIncludeTests;
import com.tngtech.archunit.junit.AnalyzeClasses;
import com.tngtech.archunit.junit.ArchTest;
import com.tngtech.archunit.lang.ArchRule;
import io.github.danielemasone.archrules.ModuleRules;
import java.util.List;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@AnalyzeClasses(packages = "com.dmasone.identity", importOptions = DoNotIncludeTests.class)
class ArchitectureRulesTest {

    private static final String ROOT = "com.dmasone.identity";

    @ArchTest
    static final ArchRule businessModulesUsePublishedContracts = ModuleRules.enforce(
            ROOT + ".[catalog|orders|payment|sharedkernel]..",
            List.of(
                    new ModuleRules.Module("catalog", List.of(required(ROOT + ".catalog..")),
                            List.of(required(ROOT + ".catalog.application")), List.of("shared-kernel")),
                    new ModuleRules.Module("orders", List.of(required(ROOT + ".orders..")),
                            List.of(required(ROOT + ".orders.application.events")), List.of("catalog", "shared-kernel")),
                    new ModuleRules.Module("payment", List.of(required(ROOT + ".payment..")),
                            List.of(), List.of("orders", "shared-kernel")),
                    new ModuleRules.Module("shared-kernel", List.of(required(ROOT + ".sharedkernel..")),
                            List.of(required(ROOT + ".sharedkernel.domain")), List.of())));

    @ArchTest
    static final ArchRule sharedKernelIsIndependent = noClasses()
            .that().resideInAPackage("..sharedkernel..")
            .should().dependOnClassesThat()
            .resideInAnyPackage("..catalog..", "..orders..", "..payment..", "..ecommerceapp..");

    @ArchTest
    static final ArchRule domainDoesNotDependOnRestOrInfrastructure = noClasses()
            .that().resideInAPackage("..domain..")
            .should().dependOnClassesThat()
            .resideInAnyPackage("..interfaces.rest..", "..infrastructure..");

    @ArchTest
    static final ArchRule domainDoesNotDependOnSpring = noClasses()
            .that().resideInAPackage("..domain..")
            .should().dependOnClassesThat()
            .resideInAnyPackage("org.springframework..");

    @ArchTest
    static final ArchRule ordersDoesNotDependOnPayment = noClasses()
            .that().resideInAPackage("..orders..")
            .should().dependOnClassesThat()
            .resideInAPackage("..payment..");

    @ArchTest
    static final ArchRule modulesDoNotReachIntoCatalogPersistence = noClasses()
            .that().resideInAnyPackage("..orders..", "..payment..")
            .should().dependOnClassesThat()
            .resideInAPackage("..catalog.infrastructure..");

    @ArchTest
    static final ArchRule businessModulesDoNotDependOnBootstrapModule = noClasses()
            .that().resideInAnyPackage("..catalog..", "..orders..", "..payment..", "..sharedkernel..")
            .should().dependOnClassesThat()
            .resideInAPackage("..ecommerceapp..");

    @ArchTest
    static final ArchRule onlyBootstrapModuleIsExecutable = classes()
            .that().areAnnotatedWith(SpringBootApplication.class)
            .should().resideInAPackage("..ecommerceapp..");

    @ArchTest
    static final ArchRule paymentReactsToOrderPlacedEvent = classes()
            .that().haveSimpleName("OrderPlacedPaymentListener")
            .should().dependOnClassesThat()
            .haveFullyQualifiedName("com.dmasone.identity.orders.application.events.OrderPlacedEvent");
}
