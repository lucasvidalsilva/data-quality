import great_expectations as gx


def build_suite(context: gx.data_context.AbstractDataContext) -> gx.ExpectationSuite:

    suite_name = "weather_data_contract"

    try:
        context.suites.delete(name=suite_name)
    except Exception:
        pass

    suite = gx.ExpectationSuite(name=suite_name)

    # ── CONTRACT 1: Coluna 'city' nunca nula ──────────────────────────
    suite.add_expectation(
        gx.expectations.ExpectColumnValuesToNotBeNull(column="city")
    )

    # ── CONTRACT 2: Temperatura entre -60°C e 60°C ───────────────────
    suite.add_expectation(
        gx.expectations.ExpectColumnValuesToBeBetween(
            column="temp", min_value=-60, max_value=60
        )
    )

    # ── CONTRACT 3: Umidade entre 0% e 100% ──────────────────────────
    suite.add_expectation(
        gx.expectations.ExpectColumnValuesToBeBetween(
            column="humidity", min_value=0, max_value=100
        )
    )

    # ── CONTRACT 4: Pressão entre 870 hPa e 1084 hPa ─────────────────
    suite.add_expectation(
        gx.expectations.ExpectColumnValuesToBeBetween(
            column="pressure", min_value=870, max_value=1084
        )
    )

    # ── CONTRACT 5: Coluna 'condition' nunca nula ─────────────────────
    suite.add_expectation(
        gx.expectations.ExpectColumnValuesToNotBeNull(column="condition")
    )

    # ── CONTRACT 6: Schema esperado deve existir ──────────────────────
    suite.add_expectation(
        gx.expectations.ExpectTableColumnsToMatchSet(
            column_set=["city", "temp", "humidity", "pressure", "condition", "ingested_at"],
            exact_match=False,
        )
    )

    suite = context.suites.add(suite)
    return suite