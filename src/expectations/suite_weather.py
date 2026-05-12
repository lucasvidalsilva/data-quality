import great_expectations as gx
import os

def create_weather_suite():
    context = gx.get_context()

    suite_name = "weather_data_contract"
    suite = context.suites.add(gx.ExpectationSuite(name=suite_name))

    # regra 1: a coluna "city" não pode conter valores nulos
    suite.add_expectation(
        gx.expectations.ExpectColumnValuesToNotBeNull(column="city")
    )

    # regra 2: a coluna "humidity" deve conter valores entre 0 e 100
    suite.add_expectation(
        gx.expectations.ExpectColumnValuesToBeBetween(
            column="humidity", min_value=0, max_value=100
        )
    )

    # regra 3: tipo de 'temperature' deve ser float
    suite.add_expectation(
        gx.expectations.ExpectColumnValuesToBeOfType(column="temp", type_="float")
    )

    print(f"Suite {suite_name} criada com sucesso!")
    return suite

if __name__ == "__main__":
    create_weather_suite()