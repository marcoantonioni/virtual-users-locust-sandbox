"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

#=============================
# import section, add what you need
#=============================
import random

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
        bool: True when subjectFromUserDictionary is found in taskSubjectText (str.find), False otherwise.
    Raises:
        AttributeError: If taskSubjectText is None or has no find method.
        TypeError: If subjectFromUserDictionary is not a str.
    """
    idx = taskSubjectText.find(subjectFromUserDictionary)
    # print("=====> isMatchingTaskSubject: ", taskSubjectText, subjectFromUserDictionary, idx)
    return idx != -1

#=============================
# the function 'buildPayloadForSubject' must be present in any payload manager
# it must return a dict() object with keys
# jsonObject = your payload in json format
# thinkTime = your particular think thime for the subject in input; if the returned value is -1 the global think thime will be used
# reimplement it as from your needs
#=============================

def buildPayloadForSubject(text: str , preExistPayload: dict = None, unitTestCreateIndex: int = None):
    """Build the payload and the think time for a task subject.

    Each "if <subject> in text" block builds the payload of one task; random values are used.

    Args:
        text (str): The subject text of the task (or "Start-<process>" when starting an instance), matched against the known subjects.
        preExistPayload (dict | None): The current payload of the task/instance (e.g. with inputData, authorizationData); None if not available. Default None.
        unitTestCreateIndex (int | None): The index of the instance being created in a unit test scenario; unused here. Default None.
    Returns:
        dict: A dict with the keys "jsonObject" (dict, the payload to send; {} when no subject matches) and "thinkTime" (int, think time in seconds for the subject; -1 means use the global think time).
    Raises:
        KeyError: If preExistPayload is not None and lacks a key expected by the matching subject (e.g. "inputData", "authorizationData").
        TypeError: If text is None or not a str/container, or preExistPayload is not a dict.
    """
    retObject = dict()
    retObject["jsonObject"] = {}
    retObject["thinkTime"] = -1

    # print("//// buildPayloadForSubject=", text)

    """
    Process: VUSLoanRequest
    key: 
    task key: 'Evaluate Loan Request Data'
    task key: 'Validate Loan Request Data'
    """
    if 'Start-VUSLoanRequest' in text:
        rndVal : int = random.randint(0, 100) + 1        
        retObject["jsonObject"] = {
            'loanRequest': {
                'userName': 'customer'+str(rndVal), 
                'amountRequested': random.randint(10000, 100000), 
                'loanDurationMonths': random.randint(12, 120), 
                'requestorAnnualNetIncome': random.randint(200000, 500000),
                'activeLoans': random.randint(0, 2),
                'badPayer': False,
                'challengeYourLuck': False
            }
        }
        # print(json.dumps(retObject["jsonObject"], indent=2))
        
        ttMin = 1
        ttMax = 2
        retObject["thinkTime"] = random.randrange(ttMin, ttMax, 1)

    if 'Evaluate Loan Request Data' in text:
        # preExistPayload (loanRequest, installmentAmount, requestorMonthlyNetIncome, riskLevel) is available here if needed

            # print(json.dumps(loanRequest, indent=2))
            # print("installmentAmount", installmentAmount)
            # print("requestorMonthlyNetIncome", requestorMonthlyNetIncome)
            # print("riskLevel", riskLevel)
        rejected = False
        rndVal : int = random.randrange(0, 10, 1)
        if rndVal == 0:
            rejected = True
        retObject["jsonObject"] = {'rejected': rejected} 

        ttMin = 10
        ttMax = 20
        retObject["thinkTime"] = random.randrange(ttMin, ttMax, 1)

    if 'Validate Loan Request Data' in text:
        # preExistPayload (loanRequest, installmentAmount, requestorMonthlyNetIncome, riskLevel) is available here if needed
            
            # print(json.dumps(loanRequest, indent=2))
            # print("installmentAmount", installmentAmount)
            # print("requestorMonthlyNetIncome", requestorMonthlyNetIncome)
            # print("riskLevel", riskLevel)
        loanAccepted = False
        rndVal : int = random.randrange(0, 5, 1)
        if rndVal > 0:
            loanAccepted = True
        retObject["jsonObject"] =  {'loanAccepted': loanAccepted}

        ttMin = 5
        ttMax = 10
        retObject["thinkTime"] = random.randrange(ttMin, ttMax, 1)

    """
    Process: VUSClaimCompleteTwoRoles 
    key: [CCTR]
    task key: 'Compile Request [CCTR]'
    task key: 'Authorize Request [CCTR]'
    """
    if 'Start-VUSClaimCompleteTwoRoles' in text:
        rndVal : int = random.randint(0, 100) + 1
        retObject["jsonObject"] = {'inputData': {'requestId': 'req'+str(rndVal), 'newCounter': rndVal}}

    if 'Compile Data [CCTR]' in text:
        rndVal : int = random.randint(0, 100) + 1
        retObject["jsonObject"] = {'inputData': {'requestId': 'reqCompiled', 'newCounter': rndVal}}

    if 'Validate Data [CCTR]' in text:
        rndVal : int = random.randint(50, 150) + 1

        if preExistPayload != None:
            # update prev values
            inputData = preExistPayload["inputData"]
            inputData["newCounter"] = rndVal
            retObject["jsonObject"] = {'inputData': inputData} 
        else:
            # new values
            retObject["jsonObject"] =  {'inputData': {'requestId': 'reqValidated', 'newCounter': rndVal}}

        retObject["thinkTime"] = random.randint(0, 5)

    """
    Process: VUSClaimCompleteAuthorize
    key: [CCA]
    task key: 'Compile Request [CCA]'
    task key: 'Authorize Request [CCA]'
    """
    if 'Start-VUSClaimCompleteAuthorize' in text:
        rndVal : int = random.randint(0, 100) + 1
        retObject["jsonObject"] = {'inputData': {'requestId': 'req'+str(rndVal), 'newCounter': rndVal}}

    if 'Compile Data [CCA]' in text:
        rndVal : int = random.randint(0, 100) + 1
        retObject["jsonObject"] = {'inputData': {'requestId': 'reqCompiled', 'newCounter': rndVal}}

    if 'Validate Data [CCA]' in text:
        authorize = False
        review = False

        rndReview : int = random.randint(0, 1) + 1
        if rndReview != 0:
            review = True
        if review == False:
            rndAuth : int = random.randint(0, 1) + 1
            if rndAuth != 0:
                authorize = True

        rndVal : int = random.randint(50, 150) + 1

        if preExistPayload != None:
            # update prev values
            inputData = preExistPayload["inputData"]
            inputData["newCounter"] = rndVal
            authorizationData = preExistPayload["authorizationData"]
            authorizationData["authorized"] = authorize
            authorizationData["review"] = review
            retObject["jsonObject"] =  {'inputData': inputData, 'authorizationData': authorizationData}
        else:
            retObject["jsonObject"] =  {'inputData': {'requestId': 'reqValidated', 'newCounter': rndVal},
                                        'authorizationData': {'authorized': authorize, 'comments': '', 'review': review}}

        retObject["thinkTime"] = random.randint(0, 5)

    return retObject
