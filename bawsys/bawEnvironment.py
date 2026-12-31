
"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

import logging
from jproperties import Properties


class BpmEnvironment:
    """Configuration of the load test, loaded from a Java-style properties file.

    Besides the methods, the class defines the names of the supported configuration keys (attributes starting with 'key') and the allowed values of some of them (attributes starting with 'val').

    Attributes:
        configFullPathName (str): Full path name of the loaded properties file, None until loadEnvironment() is called.
        configValues (jproperties.Properties): Raw properties as read from the file, None until loadEnvironment() is called.
        _values (dict): Sanitized values (quotes removed) by key, filled by loadEnvironment().
        keyBAW_* (str): Names of the configuration keys (e.g. keyBAW_BASE_HOST = "BAW_BASE_HOST").
        valBAW_* (str): Allowed values for some keys (e.g. deployment mode, users strategy, task list strategy, user order mode).
        keyBAW_ACTION_* (str): Names of the virtual user actions; keyBAW_ALL_ACTIONS is their comma separated list and keyBAW_ACTION_ACTIVATED is the value that enables an action.
    """
    configFullPathName : str = None
    configValues : Properties = None
    _values : dict = {}

    keyBAW_DEPLOYMENT_MODE : str = "BAW_DEPLOYMENT_MODE"
    valBAW_DEPLOYMENT_MODE_TRADITIONAL : str = "TRADITIONAL"
    valBAW_DEPLOYMENT_MODE_PAK_STANDALONE : str = "PAK_STANDALONE"
    valBAW_DEPLOYMENT_MODE_PAK_FEDERATED : str = "PAK_FEDERATED"

    keyBAW_IAM_HOST : str = "BAW_IAM_HOST"
    keyBAW_BASE_HOST : str = "BAW_BASE_HOST"

    keyBAW_USERS_STRATEGY : str = "BAW_USERS_STRATEGY"
    valBAW_USERS_STRATEGY_UNIQUE : str = "UNIQUE"
    valBAW_USERS_STRATEGY_TWINS : str = "TWINS"

    keyBAW_USERS_TYPE="BAW_USERS_TYPE"
    keyBAW_USERS_TYPE_VUX_NUMBERED="VUX_NUMBERED"
    keyBAW_USERS_TYPE_REAL="REAL"

    keyBAW_USER_ORDER_MODE="BAW_USER_ORDER_MODE"
    valBAW_USER_ORDER_MODE_SORTED_FIFO="SORTED_FIFO"
    valBAW_USER_ORDER_MODE_SORTED_LIFO="SORTED_LIFO"
    valBAW_USER_ORDER_MODE_SORTED_RANDOM="SORTED_RANDOM"
    
    
    keyBAW_TASK_LIST_STRATEGY : str = "BAW_TASK_LIST_STRATEGY"
    valBAW_TASK_LIST_STRATEGY_STANDALONE : str = "STANDALONE"
    valBAW_TASK_LIST_STRATEGY_FEDERATEDPORTAL : str = "FEDERATEDPORTAL"

    keyBAW_BASE_URI_SERVER : str = "BAW_BASE_URI_SERVER"

    keyBAW_PROCESS_APPLICATION_NAME : str = "BAW_PROCESS_APPLICATION_NAME"
    keyBAW_PROCESS_APPLICATION_ACRONYM : str = "BAW_PROCESS_APPLICATION_ACRONYM"
    keyBAW_PROCESS_APPLICATION_SNAPSHOT_NAME : str = "BAW_PROCESS_APPLICATION_SNAPSHOT_NAME"
    keyBAW_PROCESS_APPLICATION_SNAPSHOT_USE_TIP: str = "BAW_PROCESS_APPLICATION_SNAPSHOT_USE_TIP"
    keyBAW_PROCESS_NAMES : str = "BAW_PROCESS_NAMES"

    keyBAW_VU_THINK_TIME_MIN : str = "BAW_VU_THINK_TIME_MIN"
    keyBAW_VU_THINK_TIME_MAX : str = "BAW_VU_THINK_TIME_MAX"

    keyBAW_PROCESS_INSTANCES_MAX : str = "BAW_PROCESS_INSTANCES_MAX"

    keyBAW_POWER_USER_NAME : str = "BAW_POWER_USER_NAME"
    keyBAW_POWER_USER_PASSWORD : str = "BAW_POWER_USER_PASSWORD"

    keyBAW_IAM_USER_NAME : str = "BAW_IAM_USER_NAME"
    keyBAW_IAM_USER_PASSWORD : str = "BAW_IAM_USER_PASSWORD"

    keyBAW_VU_ACTIONS : str = "BAW_VU_ACTIONS"

    keyBAW_PAYLOAD_MANAGER : str = "BAW_PAYLOAD_MANAGER"

    keyBAW_VU_VERBOSE : str = "BAW_VU_VERBOSE"

    keyBAW_VU_IDLE_NOTIFY : str = "BAW_VU_IDLE_NOTIFY"
    keyBAW_VU_IDLE_NOTIFY_AFTER_NUM_INTERACTIONS : str = "BAW_VU_IDLE_NOTIFY_AFTER_NUM_INTERACTIONS"

    keyBAW_RUN_MODE : str = "BAW_RUN_MODE"

    keyBAW_UNIT_TEST_MAX_DURATION : str = "BAW_UNIT_TEST_MAX_DURATION"
    keyBAW_UNIT_TEST_OUT_FILE_NAME : str = "BAW_UNIT_TEST_OUT_FILE_NAME"
    keyBAW_UNIT_TEST_OUT_SQLITEDB_NAME : str = "BAW_UNIT_TEST_OUT_SQLITEDB_NAME"
    keyBAW_UNIT_TEST_OUT_USE_DB : str = "BAW_UNIT_TEST_OUT_USE_DB"
    keyBAW_UNIT_TEST_ASSERTS_MANAGER : str = "BAW_UNIT_TEST_ASSERTS_MANAGER"
    keyBAW_UNIT_TEST_RUN_ASSERTS_MANAGER : str = "BAW_UNIT_TEST_RUN_ASSERTS_MANAGER"

    keyBAW_ACTION_LOGIN="LOGIN"
    keyBAW_ACTION_CLAIM="CLAIM"
    keyBAW_ACTION_COMPLETE="COMPLETE"
    keyBAW_ACTION_GETDATA="GETDATA"
    keyBAW_ACTION_SETDATA="SETDATA"
    keyBAW_ACTION_RELEASE="RELEASE"
    keyBAW_ACTION_CREATEPROCESS="CREATEPROCESS"
    keyBAW_ACTION_REFRESH_TASK_LIST="TASK_LIST"
    keyBAW_ALL_ACTIONS=keyBAW_ACTION_LOGIN+","+keyBAW_ACTION_CLAIM+","+keyBAW_ACTION_COMPLETE+","+keyBAW_ACTION_GETDATA+","+keyBAW_ACTION_SETDATA+","+keyBAW_ACTION_RELEASE+","+keyBAW_ACTION_CREATEPROCESS+","+keyBAW_ACTION_REFRESH_TASK_LIST
    keyBAW_ACTION_ACTIVATED="YES"
    
    def loadEnvironment(self, fullPathName):
        """Load the properties file and cache its sanitized values.

        Single and double quotes are removed from every value once, so that getValue() is cheap.

        Args:
            fullPathName (str): Full path name of the properties file.
        Returns:
            None
        Raises:
            OSError: if the file cannot be opened (e.g. FileNotFoundError, PermissionError).
            TypeError: if fullPathName is not a valid path.
            UnicodeDecodeError: if the file content cannot be decoded.
        """
        self.configFullPathName = fullPathName
        self.configValues = Properties()
        with open(self.configFullPathName, 'rb') as rRrops:
            self.configValues.load(rRrops)
        # sanitize (quotes removed) once, getValue is on the hot path of every virtual user action
        self._values = {}
        for k in self.configValues.keys():
            cfgVal = self.configValues.get(k)
            if cfgVal != None:
                self._values[k] = cfgVal.data.replace('"', '').replace("'", '')

    def getValue(self, key):
        """Return the sanitized value of a configuration key.

        Args:
            key (str): Name of the configuration key.
        Returns:
            str: The value with quotes removed, or None if the key is not defined.
        Raises:
            None. (dictionary lookup with get())
        """
        return self._values.get(key)

    def dumpValues(self):
        """Write the loaded configuration to the log.

        Values of keys containing 'PASSWORD' are masked with asterisks.

        Args:
            None
        Returns:
            None
        Raises:
            AttributeError: if loadEnvironment() has not been called yet (configValues is None).
        """
        logging.info("*** BAW ENVIRONMENT ***")
        for k in self.configValues.keys():
            cfgVal = self.configValues.get(k)
            if cfgVal != None:
                # never log secrets
                value = "********" if "PASSWORD" in k.upper() else cfgVal.data
                logging.info("%s=%s", k, value)
        logging.info("***********************")
