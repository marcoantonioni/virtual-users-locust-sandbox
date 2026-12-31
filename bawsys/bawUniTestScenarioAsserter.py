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
    # compiled JSONPath expressions are cached, the same few queries are executed many times
    return parse(strQuery)

class ScenarioAsserter:

    def __init__(self, bpmEnvironment : bpmEnv.BpmEnvironment):
        self.bpmEnvironment = bpmEnvironment
        self.failures = []


    #====================================
    # Utilities
    #====================================

    def _find(self, strQuery: str, items):
        return [match.value for match in _parseJsonPath(strQuery).find(items)]

    """
    Returns a list of items where variable exists
    """
    def _queryGetVariable(self, items, _variable: str):
        return self._find("$[?"+_variable+"]", items)

    """
    Returns a list of items where values matches
    """
    def _queryGetMatchingRecords(self, items, _variable: str, _operator: str, _value: str):
        return self._find("$[?"+_variable+" "+_operator+" " + _value + "]", items)

    """
    Returns a list of process instances in the state defined by the input variable
    """
    def _queryGetAllInstancesByState(self, listOfInstances, state: str):
        return self._find("$[?(@.state=='"+state+"')]", listOfInstances)

    """
    Returns a list of variables of all processes in the state defined by the input variable
    """
    def _queryGetVariablesFromAllInstancesByState(self, listOfInstances, state: str):
        return self._find("$[?(@.state=='"+state+"')].variables", listOfInstances)

    """
    Returns a list of process instances where values matches
    """
    def _queryGetGetAllInstancesByMatchingValue(self, listOfInstances, _variable: str, _operator: str, _value: str):
        return self._find("$[?variables."+_variable+" "+_operator+" " + _value + "]", listOfInstances)

    """
    Returns a list of variables where values matches
    """
    def _queryGetVariablesFromAllMatchingValue(self, listOfInstances, _variable: str, _operator: str, _value: str):
        return self._find("$[?variables."+_variable+" "+_operator+" " + _value + "].variables", listOfInstances)

    """
    Registers a failure if not all the items satisfy the condition
    """
    def _assertAllMatch(self, assertName: str, items, var: str, operator: str, value, failedValue):
        matches = self._queryGetMatchingRecords(items, var, operator, str(value))
        if len(matches) != len(items):
            self.failures.append([assertName, var, failedValue])


    #====================================
    # Assertions
    #====================================
    
    def assertItemsCountEquals(self, items, count: int):
        if len(items) != count:
            self.failures.append(["assertItemsCountEquals", count])

    def assertItemsCountNotEquals(self, items, count: int):
        if len(items) == count:
            self.failures.append(["assertItemsCountNotEquals", count])

    # val can be a string or a number
    def assertEqual(self, items, var: str, val):
        self._assertAllMatch("assertEqual", items, var, "=", val, val)

    # val can be a string or a number
    def assertNotEqual(self, items, var: str, val):
        self._assertAllMatch("assertNotEqual", items, var, "!=", val, val)

    def assertGreaterThan(self, items, var: str, val: int):
        self._assertAllMatch("assertGreaterThan", items, var, ">", val, val)

    def assertGreaterEqualThan(self, items, var: str, val: int):
        self._assertAllMatch("assertGreaterEqualThan", items, var, ">=", val, val)

    def assertLesserThan(self, items, var: str, val: int):
        self._assertAllMatch("assertLesserThan", items, var, "<", val, val)

    def assertLesserEqualThan(self, items, var: str, val: int):
        self._assertAllMatch("assertLesserEqualThan", items, var, "<=", val, val)

    def assertNull(self, items, var: str):
        if len(self._queryGetVariable(items, var)) != 0:
            self.failures.append(["assertNull", var])

    def assertNotNull(self, items, var: str):
        if len(self._queryGetVariable(items, var)) != len(items):
            self.failures.append(["assertNotNull", var])

    def assertTrue(self, items, var: str):
        self._assertAllMatch("assertTrue", items, var, "=", "true", "true")

    def assertFalse(self, items, var: str):
        self._assertAllMatch("assertFalse", items, var, "=", "false", "false")
