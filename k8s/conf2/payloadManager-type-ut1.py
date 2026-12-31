"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

#==========================
# Create UTExample1Data json object
# 'data' of type UTExample1StartData
def newUTExample1Data():
    """Create the UTExample1Data JSON object.

    Args:
        None
    Returns:
        dict: A new dict {"data": {}, "vote": 0}; "data" is of type UTExample1StartData.
    Raises:
        None. (it only builds a dict literal)
    """
    return {"data": {}, "vote": 0}


#==========================
# Create UTExample1StartData json object
def newUTExample1StartData():
    """Create the UTExample1StartData JSON object.

    Args:
        None
    Returns:
        dict: A new dict {"counter": 0, "name": ""}.
    Raises:
        None. (it only builds a dict literal)
    """
    return {"counter": 0, "name": ""}


#=============================
# import section, add what you need
#=============================
import random, json

#=============================
# the function 'isMatchingTaskSubject' must be present in any payload manager
# it must return a Boolean, True when taskSubjectText match the subjext in a dictionary
# the default logic is: search as substring
# reimplement it as from your needs
#=============================

def isMatchingTaskSubject(taskSubjectText, subjectFromUserDictionary):
    """Check whether a task subject matches a subject of the user dictionary.

    Default implementation that every payload manager must provide; reimplement it for custom matching rules.

    Args:
        taskSubjectText (str): The task subject text to inspect.
        subjectFromUserDictionary (str): The subject (key) searched in taskSubjectText.
    Returns:
        bool: True when subjectFromUserDictionary is found in taskSubjectText as a substring, False otherwise.
    Raises:
        TypeError: If taskSubjectText is not a str/container (e.g. None) or subjectFromUserDictionary is of an incompatible type.
    """
    return subjectFromUserDictionary in taskSubjectText

#=============================
# the function 'buildPayloadForSubject' must be present in any payload manager
# it must return a dict() object with keys
# jsonObject = your payload in json format
# thinkTime = your particular think thime for the subject in input; if the returned value is -1 the global think thime will be used
# reimplement it as from your needs
#=============================

import logging
__log = False

def buildPayloadForSubject(text: str , preExistPayload: dict = None, unitTestCreateIndex: int = None):
    """Build the payload and the think time for the unit test example task subjects.

    Three scenarios are supported for "Start-VUSUnitTestExample1" (John, Mary, Hugo); the votes of the evaluator are chosen to match the expectations of the assertions. Input and output payloads are logged if the module flag __log is True.

    Args:
        text (str): The subject text of the task (or "Start-<process>" when starting an instance), matched against the known subjects.
        preExistPayload (dict | None): The current payload of the task (e.g. with evaluationForm and reviewForm); required for the "Unit Test Evaluator" and "Unit Test Approver" subjects. Default None.
        unitTestCreateIndex (int | None): The index (0, 1 or 2) of the instance being created, selecting the unit test scenario for the start subject. Default None.
    Returns:
        dict: A dict with the keys "jsonObject" (dict, the payload to send; {} when no subject matches) and "thinkTime" (int, think time in seconds for the subject; -1 means use the global think time).
    Raises:
        Exception: If the start subject receives an unitTestCreateIndex that is not 0, 1 or 2, if the Evaluator/Approver subjects receive no preExistPayload, or if the scenario 2 evaluator is in review ("Scenario error").
        KeyError: If preExistPayload lacks an expected key (e.g. "reviewForm", "evaluationForm", "data", "counter", "vote").
        TypeError: If text is None or not a str/container, or a value has an unexpected type.
    """
    retObject = dict()
    retObject["jsonObject"] = {}
    retObject["thinkTime"] = -1

    """
    Process: VUSUnitTestExample1 
    key: 
    task key: 'Unit Test Evaluator'
    task key: 'Unit Test Approver'
    """

    UT_SCENARIO_1 : int = 0
    UT_SCENARIO_2 : int = 1
    UT_SCENARIO_3 : int = 2

    #-------------------------------------------------
    if 'Start-VUSUnitTestExample1' in text:

        if __log:
            logging.info("unitTestCreateIndex [%d]", unitTestCreateIndex)

        d = newUTExample1StartData()

        # Scenarios, with up to 3 instances
        if unitTestCreateIndex == UT_SCENARIO_1:
            d['name'] = 'John'
            d['counter'] = UT_SCENARIO_1

        elif unitTestCreateIndex == UT_SCENARIO_2:
            d['name'] = 'Mary'
            d['counter'] = UT_SCENARIO_2

        elif unitTestCreateIndex == UT_SCENARIO_3:
            d['name'] = 'Hugo'
            d['counter'] = UT_SCENARIO_3
        else:
            raise Exception("Scenario error")

        retObject["jsonObject"] = {"inputData": d}

    #-------------------------------------------------
    if 'Unit Test Evaluator' in text:

        if preExistPayload != None:
            if __log:
                logging.info("Unit Test Evaluator, input payload %s", json.dumps(preExistPayload, indent=2))

            isReview = preExistPayload["reviewForm"]
            evalForm = preExistPayload["evaluationForm"]
            data = evalForm["data"]

            rndVote: int = 0
            # Scenarios
            if data["counter"] == UT_SCENARIO_1:            
                if isReview:
                    # assertion expects: Promoted with vote 6
                    rndVote = 6
                else:
                    rndVote = random.randint(0, 10)

            if data["counter"] == UT_SCENARIO_2:            
                if isReview:
                    raise Exception("Scenario error, cannot be less tahn 6")
                else:
                    rndVote = random.randint(6, 10)

            if data["counter"] == UT_SCENARIO_3:            
                if isReview:
                    # assertion expects: Not promoted with vote less than 6
                    rndVote = random.randint(0, 5)
                else:
                    rndVote = random.randint(0, 3)
            
            evalForm["vote"] = rndVote

            retObject["jsonObject"] = {"evaluationForm": evalForm}

            if __log:
                logging.info("Unit Test Evaluator, output payload %s", json.dumps(retObject, indent=2))

        else:
            raise Exception("Scenario error")

    #-------------------------------------------------
    if 'Unit Test Approver' in text:

        if preExistPayload != None:
            if __log:
                logging.info("Unit Test Approver, input payload %s", json.dumps(preExistPayload, indent=2))

            evalForm = preExistPayload["evaluationForm"]

            mustReview: bool = False
            promoteStudent: bool = False
            if preExistPayload["reviewForm"] == False:
                if evalForm["vote"] < 6:
                    mustReview = True
                else:
                    promoteStudent = True
            else:
                if evalForm["vote"] >= 6:
                    promoteStudent = True

            retObject["jsonObject"] = {"evaluationForm": evalForm, "reviewForm":mustReview, "promoteRequest":promoteStudent} 

            if __log:
                logging.info("Unit Test Approver, output payload %s", json.dumps(retObject, indent=2))

        else:
            raise Exception("Scenario error")

    return retObject
