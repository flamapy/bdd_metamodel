import pytest
from collections import defaultdict

from flamapy.core.exceptions import FlamaException
from flamapy.metamodels.configuration_metamodel.models import Configuration
from flamapy.metamodels.fm_metamodel.transformations import UVLReader
from flamapy.metamodels.bdd_metamodel.models import BDDModel
from flamapy.metamodels.bdd_metamodel.transformations import (
    FmToBDD,
    JSONReader,
    DDDMPReader,
)
from flamapy.metamodels.bdd_metamodel.operations import (
    BDDProductDistribution,
    BDDFeatureInclusionProbability,
    BDDSampling,
    BDDConfigurationsNumber,
    BDDConfigurations,
    BDDCoreFeatures,
    BDDDeadFeatures,
    BDDVariantFeatures,
    BDDSatisfiable,
    BDDPureOptionalFeatures,
    BDDUniqueFeatures,
    BDDVariability,
    BDDHomogeneity,
)


PRECISION = 4


def _read_model(path: str) -> BDDModel:
    bdd_model = None  # Initialize bdd_model to None
    if path.endswith(".uvl"):
        feature_model = UVLReader(path).transform()
        bdd_model = FmToBDD(feature_model).transform()
    elif path.endswith(".json"):
        bdd_model = JSONReader(path).transform()
    elif path.endswith(".dddmp"):
        bdd_model = DDDMPReader(path).transform()
    if bdd_model is None:
        raise ValueError(f"Unsupported file extension for path: {path}")
    return bdd_model


@pytest.mark.parametrize(
    "path, expected",
    [
        ("resources/models/uvl_models/MobilePhone.uvl", True),
        ("resources/models/uvl_models/JHipster.uvl", True),
        ("resources/models/uvl_models/Pizzas.uvl", True),
        ("resources/models/uvl_models/Pizzas_complex.uvl", True),
        ("resources/models/uvl_models/Truck.uvl", True),
        ("resources/models/uvl_models/group_cardinalities.uvl", True),
        # ('resources/models/uvl_models/Trimesh_NFM.uvl', True),
    ],
)
def test_bdd_satisfiable(path: str, expected: bool):
    bdd_model = _read_model(path)
    result = BDDSatisfiable().execute(bdd_model).get_result()
    assert result == expected


@pytest.mark.parametrize(
    "path, expected",
    [
        ("resources/models/uvl_models/MobilePhone.uvl", 14),
        ("resources/models/uvl_models/JHipster.uvl", 26256),
        ("resources/models/uvl_models/Pizzas.uvl", 42),
        ("resources/models/uvl_models/Pizzas_complex.uvl", 25),
        ("resources/models/uvl_models/Truck.uvl", 234),
        ("resources/models/uvl_models/group_cardinalities.uvl", 16),
        ("resources/models/uvl_models/mutex.uvl", 6)
        # ('resources/models/uvl_models/Trimesh_NFM.uvl', 734720),
    ],
)
def test_nconfigs(path: str, expected: int):
    bdd_model = _read_model(path)
    n_configs = BDDConfigurationsNumber().execute(bdd_model).get_result()
    assert n_configs == expected


@pytest.mark.parametrize(
    "path, expected",
    [
        ("resources/models/uvl_models/MobilePhone.uvl", [0, 0, 0, 0, 3, 2, 4, 4, 1, 0, 0]),
        (
            "resources/models/uvl_models/JHipster.uvl",
            [
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                4,
                8,
                16,
                42,
                106,
                200,
                238,
                250,
                488,
                1276,
                2688,
                4314,
                5460,
                5322,
                3696,
                1668,
                432,
                48,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
            ],
        ),
        ("resources/models/uvl_models/Pizzas.uvl", [0, 0, 0, 0, 0, 0, 0, 12, 18, 10, 2, 0, 0]),
        (
            "resources/models/uvl_models/Pizzas_complex.uvl",
            [0, 0, 0, 0, 0, 0, 0, 8, 11, 5, 1, 0, 0],
        ),
        (
            "resources/models/uvl_models/Truck.uvl",
            [
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                7,
                47,
                88,
                71,
                21,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
            ],
        ),
        (
            "resources/models/uvl_models/group_cardinalities.uvl",
            [0, 1, 0, 0, 0, 0, 8, 6, 1],
        ),
        # ('resources/models/uvl_models/Trimesh_NFM.uvl', [0, 0, 0, 1, 15, 115, 625, 2669, 9084, 24500, 52364, 89251, 122277, 135507, 121826, 88721, 51980, 24176, 8734, 2366, 452, 54, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0]),
    ],
)
def test_bdd_product_distribution(path: str, expected: list):
    bdd_model = _read_model(path)
    n_configs = BDDConfigurationsNumber().execute(bdd_model).get_result()
    dist_op = BDDProductDistribution().execute(bdd_model)
    dist = dist_op.get_result()
    assert sum(dist) == n_configs
    assert dist == expected


@pytest.mark.parametrize(
    "path, expected",
    [
        (
            "resources/models/uvl_models/MobilePhone.uvl",
            defaultdict(
                float,
                {
                    "Mobile Phone": 1.0,
                    "Calls": 1.0,
                    "Screen": 1.0,
                    "Basic": 0.1429,
                    "Color": 0.2857,
                    "High Resolution": 0.5714,
                    "GPS": 0.4286,
                    "Media": 0.6429,
                    "Camera": 0.2857,
                    "MP3": 0.5,
                },
            ),
        ),
        (
            "resources/models/uvl_models/JHipster.uvl",
            defaultdict(
                float,
                {
                    "JHipster": 1.0,
                    "Generator": 1.0,
                    "Server": 0.0518,
                    "Application": 0.9482,
                    "MicroserviceApplication": 0.0347,
                    "UaaServer": 0.0171,
                    "MicroserviceGateway": 0.2730,
                    "Monolithic": 0.6752,
                    "Authentication": 1.0,
                    "HTTPSession": 0.2706,
                    "OAuth2": 0.1341,
                    "Uaa": 0.1709,
                    "JWT": 0.4244,
                    "SocialLogin": 0.2681,
                    "Database": 0.9994,
                    "SQL": 0.9707,
                    "Cassandra": 0.0107,
                    "MongoDB": 0.0180,
                    "Hibernate2ndLvlCache": 0.6472,
                    "HazelCast": 0.3236,
                    "EhCache": 0.3236,
                    "Development": 0.9707,
                    "H2": 0.6472,
                    "PostgreSQLDev": 0.1079,
                    "MariaDBDev": 0.1079,
                    "MySql": 0.1079,
                    "DiskBased": 0.3236,
                    "InMemory": 0.3236,
                    "Production": 0.9707,
                    "MySQL": 0.3236,
                    "MariaDB": 0.3236,
                    "PostgreSQL": 0.3236,
                    "ElasticSearch": 0.4854,
                    "SpringWebSockets": 0.4741,
                    "Libsass": 0.4741,
                    "ClusteredSession": 0.4741,
                    "BackEnd": 1.0,
                    "Gradle": 0.5,
                    "Maven": 0.5,
                    "InternationalizationSupport": 0.5,
                    "Docker": 0.5,
                    "TestingFrameworks": 1.0,
                    "Protractor": 0.9482,
                    "Gatling": 1.0,
                    "Cucumber": 1.0,
                },
            ),
        ),
        (
            "resources/models/uvl_models/Pizzas.uvl",
            defaultdict(
                float,
                {
                    "Pizza": 1.0,
                    "Topping": 1.0,
                    "Salami": 0.5714,
                    "Ham": 0.5714,
                    "Mozzarella": 0.5714,
                    "Size": 1.0,
                    "Normal": 0.3333,
                    "Big": 0.6667,
                    "Dough": 1.0,
                    "Neapolitan": 0.5,
                    "Sicilian": 0.5,
                    "CheesyCrust": 0.3333,
                },
            ),
        ),
        (
            "resources/models/uvl_models/Pizzas_complex.uvl",
            defaultdict(
                float,
                {
                    "Pizza": 1.0,
                    "Topping": 1.0,
                    "Salami": 0.48,
                    "Ham": 0.48,
                    "Mozzarella": 0.64,
                    "Size": 1.0,
                    "Normal": 0.36,
                    "Big": 0.64,
                    "Dough": 1.0,
                    "Neapolitan": 0.16,
                    "Sicilian": 0.84,
                    "CheesyCrust": 0.36,
                },
            ),
        ),
        (
            "resources/models/uvl_models/Truck.uvl",
            defaultdict(
                float,
                {
                    "Truck": 1.0,
                    "Weight": 1.0,
                    "Lightweight": 0.5385,
                    "Tons12": 0.1538,
                    "Tons18": 0.3846,
                    "Heavyweight": 0.4615,
                    "Tons23": 0.3077,
                    "Tons40": 0.1538,
                    "Type": 1.0,
                    "Semitrailer": 0.2308,
                    "Tank": 0.2308,
                    "Flatbed": 0.5385,
                    "Dumper": 0.5385,
                    "Engine": 1.0,
                    "KW160": 0.2308,
                    "KW280": 0.2308,
                    "KW400": 0.5385,
                    "Cabin": 1.0,
                    "HighRoof": 0.2308,
                    "SleeperCabin": 0.1154,
                    "Bed1": 0.1154,
                    "Beds2": 0.0,
                    "Axles": 1.0,
                    "Count": 1.0,
                    "Axles2": 0.1111,
                    "MultipleRearAxles": 0.8889,
                    "Axles3": 0.2222,
                    "Axles4": 0.6667,
                    "AdditionalSteeringAxle": 0.3333,
                    "Drivetrain": 1.0,
                    "DrivenAxle1": 0.4444,
                    "DrivenAxles2": 0.3333,
                    "DrivenAxles3": 0.2222,
                },
            ),
        ),
        (
            "resources/models/uvl_models/group_cardinalities.uvl",
            defaultdict(
                float,
                {
                    "root": 1.0,
                    "test 1": 0.9375,
                    "test 2": 0.625,
                    "test 3": 0.625,
                    "test 4": 0.75,
                    "test 5": 0.75,
                    "test 6": 0.75,
                    "test 7": 0.75,
                },
            ),
        ),
        # ('resources/models/uvl_models/Trimesh_NFM.uvl', defaultdict(float,{'v0': 1.0, 'Cycle': 1.0, 'Smoother': 1.0, 'v1': 0.55, 'v2': 0.45, 'v3': 0.45, 'v4': 0.1, 'v5': 0.0, 'v6': 0.45, 'v7': 0.45, 'v8': 0.475, 'v9': 0.125, 'v10': 0.0, 'v11': 0.49825783972125437, 'v12': 0.49825783972125437, 'v13': 0.49825783972125437, 'v14': 0.49825783972125437, 'v15': 0.0, 'v16': 0.0, 'v17': 0.49825783972125437, 'v18': 0.445993031358885, 'v19': 0.445993031358885, 'v20': 0.445993031358885, 'v21': 0.10801393728222997, 'v22': 0.0, 'V': 0.5, 'F': 0.5, 'Jacobi': 0.5, 'ColorGS': 0.5, 'Line': 0.5, 'ZebraLine': 0.5})),
    ],
)
def test_probabilities(path: str, expected: dict):
    bdd_model = _read_model(path)
    probabilities = BDDFeatureInclusionProbability().execute(bdd_model).get_result()
    probabilities = {feature: round(prob, PRECISION) for feature, prob in probabilities.items()}
    expected = {feature: round(prob, PRECISION) for feature, prob in expected.items()}
    assert probabilities == expected


@pytest.mark.parametrize(
    "path, expected",
    [
        ("resources/models/uvl_models/MobilePhone.uvl", ["Mobile Phone", "Calls", "Screen"]),
        (
            "resources/models/uvl_models/JHipster.uvl",
            [
                "JHipster",
                "Generator",
                "Authentication",
                "BackEnd",
                "TestingFrameworks",
                "Gatling",
                "Cucumber",
            ],
        ),
        ("resources/models/uvl_models/Pizzas.uvl", ["Pizza", "Topping", "Size", "Dough"]),
        ("resources/models/uvl_models/Pizzas_complex.uvl", ["Pizza", "Topping", "Size", "Dough"]),
        (
            "resources/models/uvl_models/Truck.uvl",
            ["Truck", "Weight", "Type", "Engine", "Cabin", "Axles", "Count", "Drivetrain"],
        ),
        ("resources/models/uvl_models/group_cardinalities.uvl", ['root']),
    ],
)
def test_core_features(path: str, expected: list):
    bdd_model = _read_model(path)
    core_features = BDDCoreFeatures().execute(bdd_model).get_result()
    assert set(core_features) == set(expected)


@pytest.mark.parametrize(
    "path, expected",
    [
        ("resources/models/uvl_models/MobilePhone.uvl", []),
        ("resources/models/uvl_models/JHipster.uvl", []),
        ("resources/models/uvl_models/Pizzas.uvl", []),
        ("resources/models/uvl_models/Pizzas_complex.uvl", []),
        ("resources/models/uvl_models/Truck.uvl", ["Beds2"]),
        ("resources/models/uvl_models/group_cardinalities.uvl", []),
        # ('resources/models/uvl_models/Trimesh_NFM.uvl', ['v5', 'v10', 'v15', 'v16', 'v22']),
    ],
)
def test_dead_features(path: str, expected: list):
    bdd_model = _read_model(path)
    dead_features = BDDDeadFeatures().execute(bdd_model).get_result()
    assert set(dead_features) == set(expected)


@pytest.mark.parametrize(
    "path, expected",
    [
        (
            "resources/models/uvl_models/MobilePhone.uvl",
            ["Basic", "Color", "High Resolution", "GPS", "Media", "Camera", "MP3"],
        ),
        (
            "resources/models/uvl_models/JHipster.uvl",
            [
                "Server",
                "Application",
                "MicroserviceApplication",
                "UaaServer",
                "MicroserviceGateway",
                "Monolithic",
                "HTTPSession",
                "OAuth2",
                "Uaa",
                "JWT",
                "SocialLogin",
                "Database",
                "SQL",
                "Cassandra",
                "MongoDB",
                "Hibernate2ndLvlCache",
                "HazelCast",
                "EhCache",
                "Development",
                "H2",
                "PostgreSQLDev",
                "MariaDBDev",
                "MySql",
                "DiskBased",
                "InMemory",
                "Production",
                "MySQL",
                "MariaDB",
                "PostgreSQL",
                "ElasticSearch",
                "SpringWebSockets",
                "Libsass",
                "ClusteredSession",
                "Gradle",
                "Maven",
                "InternationalizationSupport",
                "Docker",
                "Protractor",
            ],
        ),
        (
            "resources/models/uvl_models/Pizzas.uvl",
            [
                "Salami",
                "Ham",
                "Mozzarella",
                "Normal",
                "Big",
                "Neapolitan",
                "Sicilian",
                "CheesyCrust",
            ],
        ),
        (
            "resources/models/uvl_models/Pizzas_complex.uvl",
            [
                "Salami",
                "Ham",
                "Mozzarella",
                "Normal",
                "Big",
                "Neapolitan",
                "Sicilian",
                "CheesyCrust",
            ],
        ),
        (
            "resources/models/uvl_models/Truck.uvl",
            [
                "DrivenAxles3",
                "SleeperCabin",
                "Bed1",
                "Axles4",
                "Axles2",
                "DrivenAxles2",
                "Tons12",
                "Axles3",
                "MultipleRearAxles",
                "KW160",
                "Lightweight",
                "DrivenAxle1",
                "Heavyweight",
                "Semitrailer",
                "KW400",
                "Dumper",
                "Tank",
                "Tons23",
                "Tons40",
                "KW280",
                "Flatbed",
                "HighRoof",
                "AdditionalSteeringAxle",
                "Tons18",
            ],
        ),
        (
            "resources/models/uvl_models/group_cardinalities.uvl",
            [
                "test 1",
                "test 2",
                "test 3",
                "test 4",
                "test 5",
                "test 6",
                "test 7",
            ],
        ),
        # ('resources/models/uvl_models/Trimesh_NFM.uvl', ['v1', 'v2', 'v3', 'v4', 'v6', 'v7', 'v8', 'v9', 'v11', 'v12', 'v13', 'v14', 'v17', 'v18', 'v19', 'v20', 'v21', 'V', 'F', 'Jacobi', 'ColorGS', 'Line', 'ZebraLine']),
    ],
)
def test_variant_features(path: str, expected: list):
    bdd_model = _read_model(path)
    variant_features = BDDVariantFeatures().execute(bdd_model).get_result()
    assert set(variant_features) == set(expected)


@pytest.mark.parametrize(
    "path, expected",
    [
        ("resources/models/uvl_models/MobilePhone.uvl", ["MP3"]),
        (
            "resources/models/uvl_models/JHipster.uvl",
            ["Gradle", "Maven", "InternationalizationSupport", "Docker"],
        ),
        ("resources/models/uvl_models/Pizzas.uvl", ["Neapolitan", "Sicilian"]),
        ("resources/models/uvl_models/Pizzas_complex.uvl", []),
        ("resources/models/uvl_models/Truck.uvl", []),
        ("resources/models/uvl_models/group_cardinalities.uvl", []),
        # ('resources/models/uvl_models/Trimesh_NFM.uvl', ['V', 'F', 'Jacobi', 'ColorGS', 'Line', 'ZebraLine']),
    ],
)
def test_pure_optional_features(path: str, expected: list):
    bdd_model = _read_model(path)
    pure_optional_features = BDDPureOptionalFeatures().execute(bdd_model).get_result()
    assert set(pure_optional_features) == set(expected)


@pytest.mark.parametrize(
    "path, expected",
    [
        ("resources/models/uvl_models/MobilePhone.uvl", []),
        ("resources/models/uvl_models/JHipster.uvl", []),
        ("resources/models/uvl_models/Pizzas.uvl", []),
        ("resources/models/uvl_models/Pizzas_complex.uvl", []),
        ("resources/models/uvl_models/Truck.uvl", []),
        ("resources/models/uvl_models/group_cardinalities.uvl", []),
        # ('resources/models/uvl_models/Trimesh_NFM.uvl', []),
    ],
)
def test_unique_features(path: str, expected: list):
    bdd_model = _read_model(path)
    unique_features = BDDUniqueFeatures().execute(bdd_model).get_result()
    assert set(unique_features) == set(expected)


@pytest.mark.parametrize(
    "path, expected_total, expected_partial",
    [
        ("resources/models/uvl_models/MobilePhone.uvl", 0.013685239491691105, 0.11023622047244094),
        ("resources/models/uvl_models/JHipster.uvl", 7.462404028047088e-10, 9.551877155934751e-08),
        ("resources/models/uvl_models/Pizzas.uvl", 0.010256410256410256, 0.16470588235294117),
        (
            "resources/models/uvl_models/Pizzas_complex.uvl",
            0.006105006105006105,
            0.09803921568627451,
        ),
        ("resources/models/uvl_models/Truck.uvl", 2.7241185310674038e-08, 1.3947487708776456e-05),
        ("resources/models/uvl_models/group_cardinalities.uvl", 0.06274509803921569, 0.12598425196850394),
        # ('resources/models/uvl_models/Trimesh_NFM.uvl',  0.0003421306611700592, 0.08758545965975043),
    ],
)
def test_variability(path: str, expected_total: float, expected_partial: float):
    bdd_model = _read_model(path)
    variability_op = BDDVariability().execute(bdd_model)
    total_variability = variability_op.total_variability()
    partial_variability = variability_op.partial_variability()
    assert round(total_variability, PRECISION) == round(expected_total, PRECISION)
    assert round(partial_variability, PRECISION) == round(expected_partial, PRECISION)


@pytest.mark.parametrize(
    "path, expected",
    [
        ("resources/models/uvl_models/MobilePhone.uvl", 0.5857142857142857),
        ("resources/models/uvl_models/JHipster.uvl", 0.5099397386417497),
        ("resources/models/uvl_models/Pizzas.uvl", 0.6706349206349206),
        ("resources/models/uvl_models/Pizzas_complex.uvl", 0.6633333333333333),
        ("resources/models/uvl_models/Truck.uvl", 0.49158249158249157),
        ("resources/models/uvl_models/group_cardinalities.uvl", 0.7734375),
    ],
)
def test_homogeneity(path: str, expected: float):
    bdd_model = _read_model(path)
    homogeneity = BDDHomogeneity().execute(bdd_model).get_result()
    assert round(homogeneity, PRECISION) == round(expected, PRECISION)


@pytest.mark.parametrize(
    "path, sample_size, expected",
    [
        ("resources/models/uvl_models/MobilePhone.uvl", 5, 5),
        ("resources/models/uvl_models/JHipster.uvl", 5, 5),
        ("resources/models/uvl_models/Pizzas.uvl", 5, 5),
        ("resources/models/uvl_models/Pizzas_complex.uvl", 5, 5),
        ("resources/models/uvl_models/Truck.uvl", 5, 5),
        ("resources/models/uvl_models/group_cardinalities.uvl", 5, 5),
    ],
)
def test_sampling(path: str, sample_size: int, expected: list):
    bdd_model = _read_model(path)
    sampling_op = BDDSampling()
    sampling_op.set_sample_size(sample_size)
    sample = sampling_op.execute(bdd_model).get_result()
    assert len(sample) == expected
    for configuration in sample:
        assert isinstance(configuration, Configuration)
        assert set(configuration.elements) == set(bdd_model.features_vars)


_COLLIDING_NAMES_UVL = """features
    Root
        optional
            "A B"
            A_B
constraints
    "A B" => !A_B
"""

_REPEATED_NAMES_UVL = """features
    Root
        optional
            A
                optional
                    X
            B
                optional
                    X
"""


def test_names_sanitizing_to_the_same_string_are_distinct_variables(tmp_path):
    # 'A B' and 'A_B' must not collapse into one BDD variable: {Root}, {Root, A B}, {Root, A_B}.
    path = tmp_path / "colliding.uvl"
    path.write_text(_COLLIDING_NAMES_UVL)
    bdd_model = _read_model(str(path))
    assert BDDConfigurationsNumber().execute(bdd_model).get_result() == 3
    probabilities = BDDFeatureInclusionProbability().execute(bdd_model).get_result()
    assert set(probabilities) == {"Root", "A B", "A_B"}
    assert BDDCoreFeatures().execute(bdd_model).get_result() == ["Root"]


def test_repeated_feature_names_are_rejected(tmp_path):
    path = tmp_path / "repeated.uvl"
    path.write_text(_REPEATED_NAMES_UVL)
    feature_model = UVLReader(str(path), allow_malformed_model=True).transform()
    with pytest.raises(FlamaException, match="repeated feature name"):
        FmToBDD(feature_model).transform()


@pytest.mark.parametrize(
    "uvl, expected_total",
    [
        # a single configuration ({R}): no variant features
        ("features\n    R\n        optional\n            A\nconstraints\n    !A\n", 1 / 3),
        # void model: no configurations, no variant features
        ("features\n    R\n        mandatory\n            A\nconstraints\n    !A\n", 0.0),
    ],
)
def test_variability_without_variant_features(tmp_path, uvl: str, expected_total: float):
    """Partial variability is 0 when there are no variant features (FLAME); it used to divide
    by 2^0 - 1 = 0."""
    path = tmp_path / "model.uvl"
    path.write_text(uvl)
    bdd_model = FmToBDD(UVLReader(str(path)).transform()).transform()
    variability_op = BDDVariability().execute(bdd_model)
    assert round(variability_op.total_variability(), PRECISION) == round(expected_total, PRECISION)
    assert variability_op.partial_variability() == 0.0


@pytest.mark.parametrize("builder", ["python", "auto"])
def test_probabilities_beyond_float_range(tmp_path, builder):
    # 1100 independent optional features and a mandatory one: 2**1100 configurations, beyond
    # what a float can hold. Probabilities, core and dead features must still be exact.
    lines = ["features", "    R", "        mandatory", "            M", "        optional"]
    lines += [f"            F{i}" for i in range(1100)]
    path = tmp_path / "wide.uvl"
    path.write_text("\n".join(lines) + "\n")
    feature_model = UVLReader(str(path)).transform()
    bdd_model = FmToBDD(feature_model, builder=builder).transform()
    assert BDDConfigurationsNumber().execute(bdd_model).get_result() == 2 ** 1100
    probabilities = BDDFeatureInclusionProbability().execute(bdd_model).get_result()
    assert probabilities["R"] == 1.0 and probabilities["M"] == 1.0
    assert all(probabilities[f"F{i}"] == 0.5 for i in range(1100))
    assert sorted(BDDCoreFeatures().execute(bdd_model).get_result()) == ["M", "R"]
    assert BDDDeadFeatures().execute(bdd_model).get_result() == []
