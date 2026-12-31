"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""


import time, random, json, sys, os, importlib.util
from base64 import b64encode
from datetime import datetime

# timeout (seconds) applied to every outgoing 'requests' call
HTTP_TIMEOUT = 60

def _getDateTimeISO8601(dateTime = None):
    if dateTime == None:
        dateTime = datetime.now()
    return dateTime.strftime("%Y-%m-%dT%H:%M:%SZ")

def _getAttributeNamesFromDictionary(varDict):
    return list(varDict)

def _cleanVarData(varDict):
    for vn in _getAttributeNamesFromDictionary(varDict):
        vnObj = varDict[vn]
        if type(vnObj) == dict:
            _cleanVarData(vnObj)
            vnObj.pop("@metadata", None)
    return varDict

def _extractPayloadOptionalThinkTime(payloadInfos: dict, user, wait: bool):
    payload = payloadInfos["jsonObject"]
    if wait == True:
        think : int = payloadInfos["thinkTime"]
        if ( think == -1):
            think : int = random.randint(user.min_think_time, user.max_think_time)
        time.sleep( think )
    return payload

def _basicAuthHeader(username, password):
    chSet : str = "latin1"
    username = username.encode(chSet)
    password = password.encode(chSet)
    return "Basic " + b64encode(b":".join((username, password))).strip().decode("ascii")

def _writeOutScenarioInstances(listOfInstances, _fullPathNameOutput, startedAtISO, endedAtISO, numOfInstances, timeExceeded, assertsMgrName):

    instances = [
        {
            "processName": inst.bpdName,
            "processId": inst.piid,
            "state": inst.executionState,
            "variables": inst.variables
        }
        for inst in (listOfInstances or [])
    ]
    infos = {}
    infos["startedAt"] = startedAtISO
    infos["endedAt"] = endedAtISO
    infos["numOfInstances"] = numOfInstances
    infos["timeExceeded"] = timeExceeded == 1
    infos["assertsManager"] = assertsMgrName
    infos["instances"] = instances

    if _fullPathNameOutput != None and _fullPathNameOutput != "":
        with open(_fullPathNameOutput, 'w') as f:
            f.write(json.dumps(infos, indent=2) + "\n")
    else:
        print()
        print(json.dumps(infos, indent=2))

def import_module(fname, package=None):
    if not os.path.isfile(fname):
        raise ModuleNotFoundError("module file not found [%s]" % fname, name=str(fname))
    # unique module name derived from the file name, so that different dynamic modules
    # (payload manager, asserts manager) do not overwrite each other in sys.modules
    modName = "bawsys.dynamic." + os.path.splitext(os.path.basename(fname))[0]
    spec = importlib.util.spec_from_file_location(modName, fname)
    if spec is None or spec.loader is None:
        raise ImportError("cannot load module from [%s]" % fname, name=modName)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[modName] = mod
    spec.loader.exec_module(mod)
    return mod

def isUnitTestRun(bpmEnvironment):
    strRunAssertsMagr = bpmEnvironment.getValue(bpmEnvironment.keyBAW_UNIT_TEST_RUN_ASSERTS_MANAGER)
    return strRunAssertsMagr != None and strRunAssertsMagr.lower() == "true"

def setupAssertsManagerModule(bpmEnvironment):
    bpmDynamicModuleAsserts = None
    if isUnitTestRun(bpmEnvironment):
        dynamicAM = bpmEnvironment.getValue(bpmEnvironment.keyBAW_UNIT_TEST_ASSERTS_MANAGER)
        if dynamicAM != None and dynamicAM != "":
            bpmDynamicModuleAsserts = import_module(dynamicAM)
    return bpmDynamicModuleAsserts

def removeSlash(srcText, begin: bool):
    # None-safe: a missing configuration value is treated as an empty string
    if not srcText:
        return ""
    if begin == False:
        if srcText[-1] in "/\\":
            return srcText[:-1]
    elif srcText[0] in "/\\":
        return srcText[1:]
    return srcText
