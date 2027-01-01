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

# timeout (seconds) applied to every non-bulk outgoing 'requests' call
HTTP_TIMEOUT = 60
# long timeout (seconds) applied to every bulk outgoing 'requests' call
LONG_HTTP_TIMEOUT = 600

def _getDateTimeISO8601(dateTime = None):
    """Format a datetime as an ISO 8601 timestamp string.

    Args:
        dateTime (datetime.datetime, optional): Datetime instance to format; defaults to None, in which case datetime.now() is used.
    Returns:
        str: Timestamp formatted as 'YYYY-MM-DDTHH:MM:SSZ'.
    Raises:
        AttributeError: if dateTime is not None and has no strftime method.
    """
    if dateTime == None:
        dateTime = datetime.now()
    return dateTime.strftime("%Y-%m-%dT%H:%M:%SZ")

def _getAttributeNamesFromDictionary(varDict):
    """Return the list of keys from a dictionary.

    Args:
        varDict (dict): Dictionary whose keys are extracted.
    Returns:
        list: Keys of varDict.
    Raises:
        TypeError: if varDict is None or not iterable.
    """
    return list(varDict)

def _cleanVarData(varDict):
    """Recursively remove '@metadata' entries from nested dictionaries in-place.

    Args:
        varDict (dict): Dictionary of BAW variable values, possibly containing nested dicts.
    Returns:
        dict: The cleaned varDict dictionary.
    Raises:
        TypeError: if varDict is None or not iterable.
    """
    for vn in _getAttributeNamesFromDictionary(varDict):
        vnObj = varDict[vn]
        if type(vnObj) == dict:
            _cleanVarData(vnObj)
            vnObj.pop("@metadata", None)
    return varDict

def _extractPayloadOptionalThinkTime(payloadInfos: dict, user, wait: bool):
    """Extract the JSON payload from a payload info dictionary and optionally sleep.

    When wait is True, sleeps for payloadInfos['thinkTime'] seconds, or a random integer
    between user.min_think_time and user.max_think_time if thinkTime is -1.

    Args:
        payloadInfos (dict): Dictionary containing 'jsonObject' and, when wait is True, 'thinkTime' (int).
        user (object): Virtual user instance providing min_think_time and max_think_time.
        wait (bool): If True, sleep for the configured think time before returning.
    Returns:
        dict: The extracted 'jsonObject' payload.
    Raises:
        KeyError: if 'jsonObject' (or 'thinkTime' when wait is True) is missing from payloadInfos.
        TypeError: if payloadInfos is None or not subscriptable.
        AttributeError: if wait is True, thinkTime is -1, and user lacks min_think_time or max_think_time.
        ValueError: if user.min_think_time > user.max_think_time or thinkTime is a negative value other than -1.
    """
    payload = payloadInfos["jsonObject"]
    if wait == True:
        think : int = payloadInfos["thinkTime"]
        if ( think == -1):
            think : int = random.randint(user.min_think_time, user.max_think_time)
        time.sleep( think )
    return payload

def _basicAuthHeader(username, password):
    """Build an HTTP Basic Authentication header value from credentials.

    Args:
        username (str): User name to encode in latin1.
        password (str): User password to encode in latin1.
    Returns:
        str: Authorization header value in the form 'Basic <base64>'.
    Raises:
        AttributeError: if username or password is None or lacks an encode method.
        UnicodeEncodeError: if username or password cannot be encoded as latin1.
    """
    chSet : str = "latin1"
    username = username.encode(chSet)
    password = password.encode(chSet)
    return "Basic " + b64encode(b":".join((username, password))).strip().decode("ascii")

def _writeOutScenarioInstances(listOfInstances, _fullPathNameOutput, startedAtISO, endedAtISO, numOfInstances, timeExceeded, assertsMgrName):
    """Write unit-test scenario execution metadata and instances as JSON.

    Writes pretty-printed JSON to _fullPathNameOutput when non-empty; otherwise prints it to stdout.

    Args:
        listOfInstances (list): List of process instance objects with bpdName, piid, executionState, and variables attributes, or None.
        _fullPathNameOutput (str): Output file path, or None/empty string to print to stdout.
        startedAtISO (str): Scenario start timestamp in ISO 8601 format.
        endedAtISO (str): Scenario end timestamp in ISO 8601 format.
        numOfInstances (int): Total number of process instances in the scenario.
        timeExceeded (int): 1 if the scenario time limit was exceeded, 0 otherwise.
        assertsMgrName (str): Name or path of the asserts manager module used.
    Returns:
        None
    Raises:
        AttributeError: if an item in listOfInstances lacks bpdName, piid, executionState, or variables.
        OSError: if opening or writing _fullPathNameOutput fails.
        TypeError: if any serialized value is not JSON-serializable.
    """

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
    """Dynamically load and execute a Python module from a file path.

    Registers the module in sys.modules under 'bawsys.dynamic.<basename>'.

    Args:
        fname (str): Path to the Python module file.
        package (str, optional): Unused package parameter kept for compatibility; defaults to None.
    Returns:
        types.ModuleType: The loaded module object.
    Raises:
        ModuleNotFoundError: if fname does not point to an existing file.
        ImportError: if a module spec or loader cannot be created for fname.
        TypeError: if fname is None or not a valid path-like object.
        Exception: any exception raised while executing the target module's top-level code.
    """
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
    """Check whether the environment is configured to run the unit-test asserts manager.

    Args:
        bpmEnvironment (bawEnvironment.BpmEnvironment): Environment configuration object.
    Returns:
        bool: True if BAW_UNIT_TEST_RUN_ASSERTS_MANAGER is 'true' (case-insensitive), False otherwise.
    Raises:
        AttributeError: if bpmEnvironment is None or lacks getValue or keyBAW_UNIT_TEST_RUN_ASSERTS_MANAGER.
    """
    strRunAssertsMagr = bpmEnvironment.getValue(bpmEnvironment.keyBAW_UNIT_TEST_RUN_ASSERTS_MANAGER)
    return strRunAssertsMagr != None and strRunAssertsMagr.lower() == "true"

def setupAssertsManagerModule(bpmEnvironment):
    """Load the configured unit-test asserts manager module when assertions are enabled.

    Args:
        bpmEnvironment (bawEnvironment.BpmEnvironment): Environment configuration object.
    Returns:
        types.ModuleType: Loaded asserts manager module, or None if assertions are disabled or no module path is configured.
    Raises:
        AttributeError: if bpmEnvironment is None or lacks expected methods/attributes.
        ModuleNotFoundError: if the configured asserts manager file does not exist.
        ImportError: if the asserts manager module cannot be loaded.
        Exception: any exception raised while executing the asserts manager module.
    """
    bpmDynamicModuleAsserts = None
    if isUnitTestRun(bpmEnvironment):
        dynamicAM = bpmEnvironment.getValue(bpmEnvironment.keyBAW_UNIT_TEST_ASSERTS_MANAGER)
        if dynamicAM != None and dynamicAM != "":
            bpmDynamicModuleAsserts = import_module(dynamicAM)
    return bpmDynamicModuleAsserts

def removeSlash(srcText, begin: bool):
    """Remove a single leading or trailing slash or backslash from a string.

    Args:
        srcText (str): Input string, or None/empty string.
        begin (bool): If True, remove a leading '/' or '\\'; if False, remove a trailing '/' or '\\'.
    Returns:
        str: The resulting string, or '' if srcText is None or empty.
    Raises:
        TypeError: if srcText is truthy and not subscriptable.
    """
    # None-safe: a missing configuration value is treated as an empty string
    if not srcText:
        return ""
    if begin == False:
        if srcText[-1] in "/\\":
            return srcText[:-1]
    elif srcText[0] in "/\\":
        return srcText[1:]
    return srcText
