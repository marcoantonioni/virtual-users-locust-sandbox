"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

#---------------------------------------------------------
# JSONPath References
# https://scrapfly.io/blog/parse-json-jsonpath-python/
# https://blogboard.io/blog/knowledge/jsonpath-python/

"""
operator	                        function
$	                                object root selector
@ or this	                        current object selector
..	                                recursive descendant selector
*	                                wildcard, selects any key of an object or index of an array
[]	                                subscript operator
[start:end:step]	                array slice operator
[?<predicate>] or (?<predicate>)	filter operator where predicate is some evaluation rule like [?price>20], more examples:
[?price > 20 & price < 10]          multiple
[?address.city = "Boston"]          for exact matches
[?description.text =~ "house"]      for containing values

-------------------------------------------------------------------------------------------------

EXPRESSION	                EXAMPLE	                        RESULT
$	                        $	                            Selects the root object
.property or ['property']	$.movies or $['movies']	        Returns a child element or property by name
*	                        $.movies[*] or $.movies[0].*	Wildcard. .* returns all fields of an element, [*] selects all members of an array
..	                        $..year	                        Recursive descent - return all values of the given property in the structure. Here: returns all years from all movies.
[index]	                    $.movies[0]	                    Returns the child element at index
[0,1]	                    $.movies[0].cast[0,1]	        Returns the first and second child elements
[start:end]	                $.movies[0].cast[:2]	        Similar to Python list slicing syntax. Return child elements at positions start through end
@	                        See below	                    Reference to current object in filtering expressions
[?(filter)]	                $.movies[?(@.year < 1990)]	    Apply a filter to selected element. Here: Returns all movies where year < 1990


-------------------------------------------------------------------------------------------------
? : Question mark, marks the beginning of an expression. Syntax used [? (Expression)]
@ : At symbol, signifies the current node being processed. Syntax used $.books[?(@.price > 100)]

Operator	Description
==	        left is equal to right (note that 1 is not equal to '1').
!=	        left is not equal to right.
<	        left is less than right.
<=	        left is less or equal to right.
>	        left is greater than right.
>=	        left is greater than or equal to right.
&&          combine predicates in AND
||          combine predicates in OR

"""


from functools import lru_cache
from jsonpath_ng.ext import parse
from bawsys import bawEnvironment as bpmEnv

@lru_cache(maxsize=None)
def _parseJsonPath(strQuery: str):
    """Parse and compile a JSONPath expression.

    Results are cached (lru_cache), because the same few queries are executed many times.

    Args:
        strQuery (str): JSONPath expression (jsonpath_ng extended syntax).
    Returns:
        jsonpath_ng.JSONPath: The compiled expression.
    Raises:
        jsonpath_ng.exceptions.JsonPathParserError: if the expression is not valid.
        jsonpath_ng.exceptions.JsonPathLexerError: if the expression contains invalid characters.
        TypeError: if strQuery is not hashable.
    """
    # compiled JSONPath expressions are cached, the same few queries are executed many times
    return parse(strQuery)

class ScenarioAsserter:
    """Collect assertions on the process instances produced by a unit test scenario.

    Each assertion method checks a condition on a list of items (dictionaries) using JSONPath filters and, if the condition is not satisfied, appends an entry to the failures list instead of raising.

    Attributes:
        bpmEnvironment (bawEnv.BpmEnvironment): Environment of the load test.
        failures (list[list]): Failed assertions; each entry is [assertionName, ...details] (e.g. [assertionName, variable, expectedValue] or [assertionName, count]).
    """

    def __init__(self, bpmEnvironment : bpmEnv.BpmEnvironment):
        """Create the asserter with an empty list of failures.

        Args:
            bpmEnvironment (bawEnv.BpmEnvironment): Environment of the load test.
        Returns:
            None
        Raises:
            None. (only assigns attributes)
        """
        self.bpmEnvironment = bpmEnvironment
        self.failures = []


    #====================================
    # Utilities
    #====================================

    def _find(self, strQuery: str, items):
        """Run a JSONPath query and return the values of the matches.

        Args:
            strQuery (str): JSONPath expression (jsonpath_ng extended syntax).
            items (list | dict): Data to query, usually a list of process instance dictionaries.
        Returns:
            list: Values of all the matching nodes, an empty list if nothing matches.
        Raises:
            jsonpath_ng.exceptions.JsonPathParserError: if the expression is not valid.
            jsonpath_ng.exceptions.JsonPathLexerError: if the expression contains invalid characters.
            TypeError: if strQuery is not hashable.
        """
        return [match.value for match in _parseJsonPath(strQuery).find(items)]

    """
    Returns a list of items where variable exists
    """
    def _queryGetVariable(self, items, _variable: str):
        """Return the items where a variable exists.

        Args:
            items (list[dict]): Items to query.
            _variable (str): JSONPath expression of the variable, relative to each item (e.g. 'variables.promoteRequest').
        Returns:
            list: The items where the variable exists, an empty list if there are none.
        Raises:
            jsonpath_ng.exceptions.JsonPathParserError: if the generated JSONPath expression is not valid.
            jsonpath_ng.exceptions.JsonPathLexerError: if the generated JSONPath expression contains invalid characters.
        """
        return self._find("$[?"+_variable+"]", items)

    """
    Returns a list of items where values matches
    """
    def _queryGetMatchingRecords(self, items, _variable: str, _operator: str, _value: str):
        """Return the items where a variable satisfies a comparison.

        Args:
            items (list[dict]): Items to query.
            _variable (str): JSONPath expression of the variable to compare.
            _operator (str): Comparison operator (==, =, !=, <, <=, >, >=).
            _value (str): Value to compare with, already formatted as it must appear in the JSONPath expression (strings quoted).
        Returns:
            list: The items that satisfy the comparison, an empty list if there are none.
        Raises:
            jsonpath_ng.exceptions.JsonPathParserError: if the generated JSONPath expression is not valid.
            jsonpath_ng.exceptions.JsonPathLexerError: if the generated JSONPath expression contains invalid characters.
        """
        return self._find("$[?"+_variable+" "+_operator+" " + _value + "]", items)

    """
    Returns a list of process instances in the state defined by the input variable
    """
    def _queryGetAllInstancesByState(self, listOfInstances, state: str):
        """Return the process instances in a given state.

        Args:
            listOfInstances (list[dict]): Process instances, each with a 'state' key.
            state (str): Execution state to search for (e.g. 'Completed').
        Returns:
            list[dict]: The process instances whose state equals the given state, an empty list if there are none.
        Raises:
            jsonpath_ng.exceptions.JsonPathParserError: if the generated JSONPath expression is not valid.
            jsonpath_ng.exceptions.JsonPathLexerError: if the generated JSONPath expression contains invalid characters.
        """
        return self._find("$[?(@.state=='"+state+"')]", listOfInstances)

    """
    Returns a list of variables of all processes in the state defined by the input variable
    """
    def _queryGetVariablesFromAllInstancesByState(self, listOfInstances, state: str):
        """Return the variables of all the process instances in a given state.

        Args:
            listOfInstances (list[dict]): Process instances, each with 'state' and 'variables' keys.
            state (str): Execution state to search for (e.g. 'Completed').
        Returns:
            list: The 'variables' values of the process instances whose state equals the given state, an empty list if there are none.
        Raises:
            jsonpath_ng.exceptions.JsonPathParserError: if the generated JSONPath expression is not valid.
            jsonpath_ng.exceptions.JsonPathLexerError: if the generated JSONPath expression contains invalid characters.
        """
        return self._find("$[?(@.state=='"+state+"')].variables", listOfInstances)

    """
    Returns a list of process instances where values matches
    """
    def _queryGetGetAllInstancesByMatchingValue(self, listOfInstances, _variable: str, _operator: str, _value: str):
        """Return the process instances where a variable satisfies a comparison.

        Args:
            listOfInstances (list[dict]): Process instances, each with a 'variables' key.
            _variable (str): Name (path) of the variable inside 'variables'.
            _operator (str): Comparison operator (==, =, !=, <, <=, >, >=).
            _value (str): Value to compare with, already formatted as it must appear in the JSONPath expression (strings quoted).
        Returns:
            list[dict]: The process instances that satisfy the comparison, an empty list if there are none.
        Raises:
            jsonpath_ng.exceptions.JsonPathParserError: if the generated JSONPath expression is not valid.
            jsonpath_ng.exceptions.JsonPathLexerError: if the generated JSONPath expression contains invalid characters.
        """
        return self._find("$[?variables."+_variable+" "+_operator+" " + _value + "]", listOfInstances)

    """
    Returns a list of variables where values matches
    """
    def _queryGetVariablesFromAllMatchingValue(self, listOfInstances, _variable: str, _operator: str, _value: str):
        """Return the variables of the process instances where a variable satisfies a comparison.

        Args:
            listOfInstances (list[dict]): Process instances, each with a 'variables' key.
            _variable (str): Name (path) of the variable inside 'variables'.
            _operator (str): Comparison operator (==, =, !=, <, <=, >, >=).
            _value (str): Value to compare with, already formatted as it must appear in the JSONPath expression (strings quoted).
        Returns:
            list: The 'variables' values of the process instances that satisfy the comparison, an empty list if there are none.
        Raises:
            jsonpath_ng.exceptions.JsonPathParserError: if the generated JSONPath expression is not valid.
            jsonpath_ng.exceptions.JsonPathLexerError: if the generated JSONPath expression contains invalid characters.
        """
        return self._find("$[?variables."+_variable+" "+_operator+" " + _value + "].variables", listOfInstances)

    """
    Registers a failure if not all the items satisfy the condition
    """
    def _assertAllMatch(self, assertName: str, items, var: str, operator: str, value, failedValue):
        """Register a failure if not all the items satisfy the condition.

        On failure the entry is appended to the failures list; no exception is raised for a failed assertion.

        Args:
            assertName (str): Name of the assertion, stored in the failure entry.
            items (list[dict]): Items to check.
            var (str): JSONPath expression of the variable to check.
            operator (str): Comparison operator (==, =, !=, <, <=, >, >=).
            value (str | int | float): Value to compare with; it is converted with str() into the expression.
            failedValue (str | int | float): Value stored in the failure entry [assertName, var, failedValue].
        Returns:
            None
        Raises:
            jsonpath_ng.exceptions.JsonPathParserError: if the generated JSONPath expression is not valid.
            jsonpath_ng.exceptions.JsonPathLexerError: if the generated JSONPath expression contains invalid characters.
        """
        matches = self._queryGetMatchingRecords(items, var, operator, str(value))
        if len(matches) != len(items):
            self.failures.append([assertName, var, failedValue])


    #====================================
    # Assertions
    #====================================
    
    def assertItemsCountEquals(self, items, count: int):
        """Assert that the number of items equals the given count.

        On failure ['assertItemsCountEquals', count] is appended to the failures list.

        Args:
            items (list): Items to count.
            count (int): Expected number of items.
        Returns:
            None
        Raises:
            TypeError: if items has no length (e.g. None).
        """
        if len(items) != count:
            self.failures.append(["assertItemsCountEquals", count])

    def assertItemsCountNotEquals(self, items, count: int):
        """Assert that the number of items differs from the given count.

        On failure ['assertItemsCountNotEquals', count] is appended to the failures list.

        Args:
            items (list): Items to count.
            count (int): Number of items that is not expected.
        Returns:
            None
        Raises:
            TypeError: if items has no length (e.g. None).
        """
        if len(items) == count:
            self.failures.append(["assertItemsCountNotEquals", count])

    # val can be a string or a number
    def assertEqual(self, items, var: str, val):
        """Assert that the variable equals the value in all the items; a string value must be passed already quoted as required by the JSONPath syntax.

        On failure ['assertEqual', var, val] is appended to the failures list.

        Args:
            items (list[dict]): Items to check, usually the process instances read from the test scenario database.
            var (str): JSONPath expression of the variable to check, relative to each item (e.g. 'variables.promoteRequest').
            val (str | int | float): Value to compare with.
        Returns:
            None
        Raises:
            jsonpath_ng.exceptions.JsonPathParserError: if the generated JSONPath expression is not valid.
            jsonpath_ng.exceptions.JsonPathLexerError: if the generated JSONPath expression contains invalid characters.
        """
        self._assertAllMatch("assertEqual", items, var, "=", val, val)

    # val can be a string or a number
    def assertNotEqual(self, items, var: str, val):
        """Assert that the variable differs from the value in all the items; a string value must be passed already quoted as required by the JSONPath syntax.

        On failure ['assertNotEqual', var, val] is appended to the failures list.

        Args:
            items (list[dict]): Items to check, usually the process instances read from the test scenario database.
            var (str): JSONPath expression of the variable to check, relative to each item (e.g. 'variables.promoteRequest').
            val (str | int | float): Value to compare with.
        Returns:
            None
        Raises:
            jsonpath_ng.exceptions.JsonPathParserError: if the generated JSONPath expression is not valid.
            jsonpath_ng.exceptions.JsonPathLexerError: if the generated JSONPath expression contains invalid characters.
        """
        self._assertAllMatch("assertNotEqual", items, var, "!=", val, val)

    def assertGreaterThan(self, items, var: str, val: int):
        """Assert that the variable is greater than the value in all the items.

        On failure ['assertGreaterThan', var, val] is appended to the failures list.

        Args:
            items (list[dict]): Items to check, usually the process instances read from the test scenario database.
            var (str): JSONPath expression of the variable to check, relative to each item (e.g. 'variables.promoteRequest').
            val (int): Value to compare with.
        Returns:
            None
        Raises:
            jsonpath_ng.exceptions.JsonPathParserError: if the generated JSONPath expression is not valid.
            jsonpath_ng.exceptions.JsonPathLexerError: if the generated JSONPath expression contains invalid characters.
        """
        self._assertAllMatch("assertGreaterThan", items, var, ">", val, val)

    def assertGreaterEqualThan(self, items, var: str, val: int):
        """Assert that the variable is greater than or equal to the value in all the items.

        On failure ['assertGreaterEqualThan', var, val] is appended to the failures list.

        Args:
            items (list[dict]): Items to check, usually the process instances read from the test scenario database.
            var (str): JSONPath expression of the variable to check, relative to each item (e.g. 'variables.promoteRequest').
            val (int): Value to compare with.
        Returns:
            None
        Raises:
            jsonpath_ng.exceptions.JsonPathParserError: if the generated JSONPath expression is not valid.
            jsonpath_ng.exceptions.JsonPathLexerError: if the generated JSONPath expression contains invalid characters.
        """
        self._assertAllMatch("assertGreaterEqualThan", items, var, ">=", val, val)

    def assertLesserThan(self, items, var: str, val: int):
        """Assert that the variable is lower than the value in all the items.

        On failure ['assertLesserThan', var, val] is appended to the failures list.

        Args:
            items (list[dict]): Items to check, usually the process instances read from the test scenario database.
            var (str): JSONPath expression of the variable to check, relative to each item (e.g. 'variables.promoteRequest').
            val (int): Value to compare with.
        Returns:
            None
        Raises:
            jsonpath_ng.exceptions.JsonPathParserError: if the generated JSONPath expression is not valid.
            jsonpath_ng.exceptions.JsonPathLexerError: if the generated JSONPath expression contains invalid characters.
        """
        self._assertAllMatch("assertLesserThan", items, var, "<", val, val)

    def assertLesserEqualThan(self, items, var: str, val: int):
        """Assert that the variable is lower than or equal to the value in all the items.

        On failure ['assertLesserEqualThan', var, val] is appended to the failures list.

        Args:
            items (list[dict]): Items to check, usually the process instances read from the test scenario database.
            var (str): JSONPath expression of the variable to check, relative to each item (e.g. 'variables.promoteRequest').
            val (int): Value to compare with.
        Returns:
            None
        Raises:
            jsonpath_ng.exceptions.JsonPathParserError: if the generated JSONPath expression is not valid.
            jsonpath_ng.exceptions.JsonPathLexerError: if the generated JSONPath expression contains invalid characters.
        """
        self._assertAllMatch("assertLesserEqualThan", items, var, "<=", val, val)

    def assertNull(self, items, var: str):
        """Assert that the variable does not exist in any of the items.

        On failure ['assertNull', var] is appended to the failures list.

        Args:
            items (list[dict]): Items to check, usually the process instances read from the test scenario database.
            var (str): JSONPath expression of the variable to check, relative to each item (e.g. 'variables.promoteRequest').
        Returns:
            None
        Raises:
            jsonpath_ng.exceptions.JsonPathParserError: if the generated JSONPath expression is not valid.
            jsonpath_ng.exceptions.JsonPathLexerError: if the generated JSONPath expression contains invalid characters.
        """
        if len(self._queryGetVariable(items, var)) != 0:
            self.failures.append(["assertNull", var])

    def assertNotNull(self, items, var: str):
        """Assert that the variable exists in all the items.

        On failure ['assertNotNull', var] is appended to the failures list.

        Args:
            items (list[dict]): Items to check, usually the process instances read from the test scenario database.
            var (str): JSONPath expression of the variable to check, relative to each item (e.g. 'variables.promoteRequest').
        Returns:
            None
        Raises:
            jsonpath_ng.exceptions.JsonPathParserError: if the generated JSONPath expression is not valid.
            jsonpath_ng.exceptions.JsonPathLexerError: if the generated JSONPath expression contains invalid characters.
        """
        if len(self._queryGetVariable(items, var)) != len(items):
            self.failures.append(["assertNotNull", var])

    def assertTrue(self, items, var: str):
        """Assert that the variable equals true in all the items.

        On failure ['assertTrue', var, 'true'] is appended to the failures list.

        Args:
            items (list[dict]): Items to check, usually the process instances read from the test scenario database.
            var (str): JSONPath expression of the variable to check, relative to each item (e.g. 'variables.promoteRequest').
        Returns:
            None
        Raises:
            jsonpath_ng.exceptions.JsonPathParserError: if the generated JSONPath expression is not valid.
            jsonpath_ng.exceptions.JsonPathLexerError: if the generated JSONPath expression contains invalid characters.
        """
        self._assertAllMatch("assertTrue", items, var, "=", "true", "true")

    def assertFalse(self, items, var: str):
        """Assert that the variable equals false in all the items.

        On failure ['assertFalse', var, 'false'] is appended to the failures list.

        Args:
            items (list[dict]): Items to check, usually the process instances read from the test scenario database.
            var (str): JSONPath expression of the variable to check, relative to each item (e.g. 'variables.promoteRequest').
        Returns:
            None
        Raises:
            jsonpath_ng.exceptions.JsonPathParserError: if the generated JSONPath expression is not valid.
            jsonpath_ng.exceptions.JsonPathLexerError: if the generated JSONPath expression contains invalid characters.
        """
        self._assertAllMatch("assertFalse", items, var, "=", "false", "false")
