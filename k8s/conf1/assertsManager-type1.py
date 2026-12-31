"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

import json, logging

from jsonpath_ng.ext import parse

from bawsys import bawUniTestScenarioAsserter as scenAssert



__log = True


#---------------------------------------------------------
# Process instances
#---------------------------------------------------------

def exampleGetInstancesInState(asserter: scenAssert.ScenarioAsserter, listOfInstances):
    """Example: log the process instances that are in the Active state.

    The matching instances are logged with logging.info (details only if the module flag __log is True). The query uses the protected asserter method _queryGetAllInstancesByState.

    Args:
        asserter (scenAssert.ScenarioAsserter): The asserter offering the prebuilt queries and assertions.
        listOfInstances (list[dict]): The process instances of the unit test scenario, each a dict with at least the keys "state" and "variables".
    Returns:
        None
    Raises:
        jsonpath_ng.exceptions.JsonPathParserError: If the generated JSONPath query cannot be parsed.
        TypeError: If listOfInstances is None or not iterable/sized.
    """
    matches = asserter._queryGetAllInstancesByState(listOfInstances, "Active")
    
    logging.info("exampleGetInstancesInState %d", len(matches))
    if __log:
        for match in matches:
            logging.info("exampleGetInstancesInState %s", match)


#---------------------------------------------------------
# Variables by process instance state
#---------------------------------------------------------

def exampleGetVariablesFromAllCompleted(asserter: scenAssert.ScenarioAsserter, listOfInstances):
    """Example: log the variables of all the Completed process instances.

    The matches are logged with logging.info (details only if the module flag __log is True). The query uses the protected asserter method _queryGetVariablesFromAllInstancesByState.

    Args:
        asserter (scenAssert.ScenarioAsserter): The asserter offering the prebuilt queries and assertions.
        listOfInstances (list[dict]): The process instances of the unit test scenario, each a dict with at least the keys "state" and "variables".
    Returns:
        None
    Raises:
        jsonpath_ng.exceptions.JsonPathParserError: If the generated JSONPath query cannot be parsed.
        TypeError: If listOfInstances is None or not iterable/sized.
    """
    matches = asserter._queryGetVariablesFromAllInstancesByState(listOfInstances, "Completed")

    logging.info("exampleGetVariablesFromAllCompleted %d", len(matches))
    if __log:
        for match in matches:
            logging.info("exampleGetVariablesFromAllCompleted %s", match)

def exampleGetVariablesFromAllActive(asserter: scenAssert.ScenarioAsserter, listOfInstances):
    """Example: log the variables of all the Active process instances.

    The matches are logged with logging.info (details only if the module flag __log is True). The query uses the protected asserter method _queryGetVariablesFromAllInstancesByState.

    Args:
        asserter (scenAssert.ScenarioAsserter): The asserter offering the prebuilt queries and assertions.
        listOfInstances (list[dict]): The process instances of the unit test scenario, each a dict with at least the keys "state" and "variables".
    Returns:
        None
    Raises:
        jsonpath_ng.exceptions.JsonPathParserError: If the generated JSONPath query cannot be parsed.
        TypeError: If listOfInstances is None or not iterable/sized.
    """
    matches = asserter._queryGetVariablesFromAllInstancesByState(listOfInstances, "Active")

    logging.info("exampleGetVariablesFromAllActive %d", len(matches))
    if __log:
        for match in matches:
            logging.info("exampleGetVariablesFromAllActive %s", match)


#---------------------------------------------------------
# Queries with comparison operator
#---------------------------------------------------------

def exampleGetVariablesFromAllCounterLessOrEqualThan(asserter: scenAssert.ScenarioAsserter, listOfInstances, threshold: int):
    """Example: log the variables of the instances whose inputData.newCounter is lower than or equal to a threshold.

    The matches are logged with logging.info (details only if the module flag __log is True).

    Args:
        asserter (scenAssert.ScenarioAsserter): The asserter offering the prebuilt queries and assertions.
        listOfInstances (list[dict]): The process instances of the unit test scenario, each a dict with at least the keys "state" and "variables".
        threshold (int): The counter value used as the comparison limit.
    Returns:
        None
    Raises:
        jsonpath_ng.exceptions.JsonPathParserError: If the generated JSONPath query cannot be parsed.
        TypeError: If listOfInstances is None or not iterable/sized.
    """
    matches = asserter._queryGetVariablesFromAllMatchingValue(listOfInstances, "inputData.newCounter", "<=", str(threshold))

    logging.info("exampleGetVariablesFromAllCounterLessOrEqualThan %d %d", len(matches), threshold)
    if __log:
        for match in matches:
            logging.info("exampleGetVariablesFromAllCounterLessOrEqualThan %s", match)


def exampleGetVariablesFromAllCounterGreaterThan(asserter: scenAssert.ScenarioAsserter, listOfInstances, threshold: int):
    """Example: log the variables of the instances whose inputData.newCounter is greater than a threshold.

    The matches are logged with logging.info (details only if the module flag __log is True).

    Args:
        asserter (scenAssert.ScenarioAsserter): The asserter offering the prebuilt queries and assertions.
        listOfInstances (list[dict]): The process instances of the unit test scenario, each a dict with at least the keys "state" and "variables".
        threshold (int): The counter value used as the comparison limit.
    Returns:
        None
    Raises:
        jsonpath_ng.exceptions.JsonPathParserError: If the generated JSONPath query cannot be parsed.
        TypeError: If listOfInstances is None or not iterable/sized.
    """
    matches = asserter._queryGetVariablesFromAllMatchingValue(listOfInstances, "inputData.newCounter", ">", str(threshold))

    logging.info("exampleGetVariablesFromAllCounterGreaterThan %d %d", len(matches), threshold)
    if __log:
        for match in matches:
            logging.info("exampleGetVariablesFromAllCounterGreaterThan %s", match)


#---------------------------------------------------------
# Queries with logical operators and and or
#---------------------------------------------------------

def exampleGetVariablesFromAllCompletedAndCounterLessThan(asserter: scenAssert.ScenarioAsserter, listOfInstances, threshold: int):
    """Example: log the variables of the Completed instances whose inputData.newCounter is lower than or equal to a threshold.

    It shows a JSONPath query with a logical AND (&), built and executed directly with jsonpath_ng, without using the asserter. The matches are logged with logging.info (details only if the module flag __log is True).

    Args:
        asserter (scenAssert.ScenarioAsserter): The asserter offering the prebuilt queries and assertions.
        listOfInstances (list[dict]): The process instances of the unit test scenario, each a dict with at least the keys "state" and "variables".
        threshold (int): The counter value used as the comparison limit.
    Returns:
        None
    Raises:
        jsonpath_ng.exceptions.JsonPathParserError: If the generated JSONPath query cannot be parsed.
        TypeError: If listOfInstances is None or not iterable/sized.
    """
    strQuery = "$[?(@.state=='Completed' & @.variables.inputData.newCounter <= " + str(threshold) + " )].variables"
    jpQuery = parse(strQuery)
    matches = [match.value for match in jpQuery.find(listOfInstances)]

    logging.info("exampleGetVariablesFromAllCompletedAndCounterLessThan %d %d", len(matches), threshold)
    if __log:
        for match in matches:
            logging.info("exampleGetVariablesFromAllCompletedAndCounterLessThan %s", match)

def exampleGetVariablesFromAllActiveAndCounterLessThan(asserter: scenAssert.ScenarioAsserter, listOfInstances, threshold: int):
    """Example: log the variables of the Active instances whose inputData.newCounter is lower than or equal to a threshold.

    It shows a JSONPath query with a logical AND (&), built and executed directly with jsonpath_ng, without using the asserter. The matches are logged with logging.info (details only if the module flag __log is True).

    Args:
        asserter (scenAssert.ScenarioAsserter): The asserter offering the prebuilt queries and assertions.
        listOfInstances (list[dict]): The process instances of the unit test scenario, each a dict with at least the keys "state" and "variables".
        threshold (int): The counter value used as the comparison limit.
    Returns:
        None
    Raises:
        jsonpath_ng.exceptions.JsonPathParserError: If the generated JSONPath query cannot be parsed.
        TypeError: If listOfInstances is None or not iterable/sized.
    """
    strQuery = "$[?(@.state=='Active' & @.variables.inputData.newCounter <= " + str(threshold) + " )].variables"
    jpQuery = parse(strQuery)
    matches = [match.value for match in jpQuery.find(listOfInstances)]

    logging.info("exampleGetVariablesFromAllActiveAndCounterLessThan %d %d", len(matches), threshold)
    if __log:
        for match in matches:
            logging.info("exampleGetVariablesFromAllActiveAndCounterLessThan %s", match)


def exampleCompositeQueries(asserter: scenAssert.ScenarioAsserter, listOfInstances):
    """Example: chain two queries, the second one filters the result of the first one.

    First selects the variables of the Active instances (printed as JSON on the console), then keeps the records with inputData.newCounter lower than 51. The result is logged with logging.info.

    Args:
        asserter (scenAssert.ScenarioAsserter): The asserter offering the prebuilt queries and assertions.
        listOfInstances (list[dict]): The process instances of the unit test scenario, each a dict with at least the keys "state" and "variables".
    Returns:
        None
    Raises:
        jsonpath_ng.exceptions.JsonPathParserError: If the generated JSONPath query cannot be parsed.
        TypeError: If listOfInstances is None or not iterable/sized.
    """
    matches = asserter._queryGetVariablesFromAllInstancesByState(listOfInstances, "Active")
    print(json.dumps(matches, indent=2))
    matches2 = asserter._queryGetMatchingRecords(matches, "inputData.newCounter", "<", "51")

    logging.info("exampleCompositeQueries first[%d] second[%d]", len(matches), len(matches2))
    if __log:
        for match in matches2:
            logging.info("exampleCompositeQueries %s", match)


#---------------------------------------------------------
# Main function
#---------------------------------------------------------

def executeAsserts(asserter: scenAssert.ScenarioAsserter, listOfInstances):
    """Entry point called by the unit test framework: run all the example queries.

    Replace the body with your own assertions. Here the example functions are called with thresholds 50 and 100; results are only logged and no failure is registered on the asserter.

    Args:
        asserter (scenAssert.ScenarioAsserter): The asserter offering the prebuilt queries and assertions.
        listOfInstances (list[dict]): The process instances of the unit test scenario, each a dict with at least the keys "state" and "variables".
    Returns:
        None
    Raises:
        jsonpath_ng.exceptions.JsonPathParserError: If the generated JSONPath query cannot be parsed.
        TypeError: If listOfInstances is None or not iterable/sized.
        TypeError: If listOfInstances contains values that are not JSON serializable (only when the module flag __log is True).
    """
    logging.info("======> executeAsserts, tot instances: %d", len(listOfInstances))
    if __log:
        logging.info(json.dumps(listOfInstances, indent=2))

    exampleGetInstancesInState(asserter, listOfInstances)
    exampleGetVariablesFromAllCompleted(asserter, listOfInstances)
    exampleGetVariablesFromAllActive(asserter, listOfInstances)
    exampleGetVariablesFromAllCounterLessOrEqualThan(asserter, listOfInstances, 50)
    exampleGetVariablesFromAllCounterGreaterThan(asserter, listOfInstances, 50)
    exampleGetVariablesFromAllCompletedAndCounterLessThan(asserter, listOfInstances, 100)
    exampleGetVariablesFromAllActiveAndCounterLessThan(asserter, listOfInstances, 100)

    exampleCompositeQueries(asserter, listOfInstances)

"""
with open('./outputdata/unittest-scenario1-bis.json') as f:
    d = json.load(f)
    # logging.info(json.dumps(d, indent=2))

    jeState = parse('$[*].DATA.state')
    jeAuthData = parse('$[*].DATA.variables.authorizationData')    

    jeCounter = parse("$[?(@.DATA.variables.inputData.newCounter < 70)].PID")
    
    for match in jeState.find(d):
        logging.info(f'state: {match.value}')

    logging.info()
    for match in jeAuthData.find(d):
        logging.info(f'authData: {match.value}')

    logging.info()
    for match in jeCounter.find(d):
        logging.info(f'counter: {match.value}')
"""


"""
with open('/home/marco/locust/studio/virtual-users-locust-sandbox/outputdata/movies.json') as movies_json:
	movies = json.load(movies_json)
	
# query = "$.movies[?(@.cast[:] =~ 'De Niro')].title"
query = "$[?(@.year < 1995)].title"

jsonpath_expression = parse(query)

for match in jsonpath_expression.find(movies):
    logging.info(match.value)
"""


"""
import json
from jsonpath_ng import jsonpath, parse

# Define your JSON data
data = {
    "books": [
        {
            "title": "The Catcher in the Rye",
            "author": "J.D. Salinger",
            "year": 1951,
            "genre": "Fiction"
        },
        {
            "title": "To Kill a Mockingbird",
            "author": "Harper Lee",
            "year": 1960,
            "genre": "Fiction"
        },
        {
            "title": "1984",
            "author": "George Orwell",
            "year": 1949,
            "genre": "Fiction"
        }
    ]
}

# Define your JSONPath expression
expression = parse("$.books[?(@.author=='J.D. Salinger' and @.year==1951 or @.genre=='Fiction')].title, $.books[?(@.author=='J.D. Salinger' and @.year==1951 or @.genre=='Fiction')].year")

# Apply the JSONPath expression to the JSON data
matches = [match.value for match in expression.find(data)]

# Print the results
logging.info(matches)

"""