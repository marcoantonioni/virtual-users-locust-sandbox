"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

import requests, logging, random
import bawsys.bawEnvironment as bpmEnv
import bawsys.bawSystem as bpmSys
import bawsys.bawUtils as bawUtils

requests.packages.urllib3.disable_warnings() 

class BpmExposedProcessManager:
    """Loads and keeps the exposed (startable) processes of the configured process application.

    Attributes:
        exposedProcesses (dict): Map of the process key (str) to its bawSys.BpmExposedProcessInfo.
        exposedForUserCache (set): (user name, process key) tuples already verified as startable by the user.
        appName (str): Process application name, None until the exposed processes are loaded.
        appAcronym (str): Process application acronym, None until loaded.
        appId (str): Process application id, None until loaded.
        bpdId (str): Business process definition id, None if not set.
        snapshotName (str): Snapshot name (empty string for the tip), None until loaded.
        tip (bool): True if the tip of the application is used.
        appProcessNames (list): Names (str) of the configured processes, None until loaded.
    """

    def __init__(self):
        """Create an empty manager.

        Args:
            None
        Returns:
            None
        Raises:
            None. (only attributes are initialized)
        """
        self.exposedProcesses = dict()
        # (userName, process key) of the processes already verified as startable by the user
        self.exposedForUserCache = set()
        self.appName = None
        self.appAcronym = None
        self.appId = None
        self.bpdId = None
        self.snapshotName = None
        self.tip = False
        self.appProcessNames = None
      
    def addProcessInfos(self, key: str, processInfo: bpmSys.BpmExposedProcessInfo):
        """Add (or replace) the information of an exposed process.

        Args:
            key (str): Key identifying the process.
            processInfo (bawSys.BpmExposedProcessInfo): Information about the exposed process.
        Returns:
            None
        Raises:
            None. (dictionary assignment)
        """
        self.exposedProcesses[key] = processInfo  

    def hasExposedProcesses(self):
        """Check whether at least one exposed process is available.

        Args:
            None
        Returns:
            bool: True if at least one exposed process is stored, False otherwise.
        Raises:
            None. (only the dictionary size is read)
        """
        return len(self.exposedProcesses) > 0

    def removeProcessInfos(self, key: str):
        """Remove the information of an exposed process.

        Args:
            key (str): Key identifying the process.
        Returns:
            None
        Raises:
            KeyError: if the key is not present.
        """
        self.exposedProcesses.pop(key)

    def getProcessInfos(self, key: str):
        """Return the information of an exposed process.

        Args:
            key (str): Key identifying the process.
        Returns:
            bawSys.BpmExposedProcessInfo: The process information, or None if the key is not present.
        Raises:
            None. (a missing key returns None)
        """
        return self.exposedProcesses.get(key)

    def getKeys(self):
        """Return the keys of the stored exposed processes.

        Args:
            None
        Returns:
            list: List of the process keys (str).
        Raises:
            None. (a copy of the keys is returned)
        """
        return list(self.exposedProcesses)
    
    def getAppName(self):
        """Return the process application name.

        Args:
            None
        Returns:
            str: The process application name, None if not set.
        Raises:
            None. (plain attribute access)
        """
        return self.appName
    
    def getAppAcronym(self):
        """Return the process application acronym.

        Args:
            None
        Returns:
            str: The process application acronym, None if not set.
        Raises:
            None. (plain attribute access)
        """
        return self.appAcronym
    
    def getAppId(self):
        """Return the process application id.

        Args:
            None
        Returns:
            str: The process application id, None if not set.
        Raises:
            None. (plain attribute access)
        """
        return self.appId

    def getBpdId(self):
        """Return the business process definition id.

        Args:
            None
        Returns:
            str: The business process definition id, None if not set.
        Raises:
            None. (plain attribute access)
        """
        return self.bpdId

    def getSnapshotName(self):
        """Return the snapshot name.

        Args:
            None
        Returns:
            str: The snapshot name, None if not set.
        Raises:
            None. (plain attribute access)
        """
        return self.snapshotName
        
    def isTip(self):
        """Tell whether the tip of the process application is used.

        Args:
            None
        Returns:
            bool: True if the tip is used, False otherwise.
        Raises:
            None. (plain attribute access)
        """
        return self.tip
    
    def getAppProcessNames(self):
        """Return the names of the configured processes.

        Args:
            None
        Returns:
            list: Names (str) of the processes from BAW_PROCESS_NAMES, None if the exposed processes were not loaded.
        Raises:
            None. (plain attribute access)
        """
        return self.appProcessNames
    
    def nextRandomProcessInfos(self):
        """Pick a random exposed process.

        Args:
            None
        Returns:
            bawSys.BpmExposedProcessInfo: A randomly chosen process information, or None if there are no exposed processes.
        Raises:
            None. (an empty set of processes is handled by returning None)
        """
        processInfo = None
        processInfoKeys = self.getKeys()
        totalKeys = len(processInfoKeys)
        if totalKeys >= 1:
            rndIdx : int = random.randint(0, (totalKeys-1))
            key = processInfoKeys[rndIdx]
            processInfo = self.getProcessInfos(key)  
        return processInfo 

    def LoadProcessInstancesInfos(self, bpmEnvironment : bpmEnv.BpmEnvironment, environment):
        """Log in with the power user and load the exposed processes of the configured application.

        The processes matching the application name, acronym, snapshot (or tip) and BAW_PROCESS_NAMES are stored in the manager. Configuration errors, an unsuccessful response or a failed login are logged; in those cases, and when no process is found, the Locust runner is asked to quit if an environment is given. An invalid response of a request with status >= 300 is only logged.

        Args:
            bpmEnvironment (bawEnv.BpmEnvironment): Environment providing the server URLs, the power user and the application settings.
            environment (locust.env.Environment): Locust environment whose runner is quit on fatal errors, may be None.
        Returns:
            str: The login token (Zen bearer token, or the cookies of the traditional login as requests.cookies.RequestsCookieJar), or None if the login failed.
        Raises:
            requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) during the login or the exposed processes request.
            ValueError: if a login response or a 200 response body is not valid JSON.
            KeyError: if a login response or a 200 response lacks the expected keys.
            AttributeError: if the power user credentials are not configured (traditional mode) or the environment has no runner.
            UnicodeEncodeError: if the credentials cannot be encoded as latin1 (traditional mode).
            TypeError: if the list of exposed items is None or a process key cannot be built from missing values.
        """
        hostUrl = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_HOST), False)
        token = None

        userName = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_POWER_USER_NAME)
        userPassword = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_POWER_USER_PASSWORD)
        if bpmSys._isBawTraditional(bpmEnvironment):
            token = bpmSys._loginTraditional(bpmEnvironment, userName, userPassword) 
        else:
            token = bpmSys._loginZen(bpmEnvironment, userName, userPassword)
        if token != None:
            # 20240818
            federatedDeployment = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_DEPLOYMENT_MODE) == bpmEnv.BpmEnvironment.valBAW_DEPLOYMENT_MODE_PAK_FEDERATED

            response = None
            baseUri = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_URI_SERVER), False)

            # 20240818
            if federatedDeployment == True:
                urlExposed = hostUrl+"/pfs/rest/bpm/federated/v1/launchableEntities?avoidBasicAuthChallenge=true"
            else:
                urlExposed = hostUrl+baseUri+"/rest/bpm/wle/v1/exposed/process?excludeProcessStartUrl=false"

            # print("==>> LoadProcessInstancesInfos %s", urlExposed)

            my_headers = None
            if bpmSys._isBawTraditional(bpmEnvironment):
                my_headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
                response = requests.get(url=urlExposed, headers=my_headers, cookies=token, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
            else:
                my_headers = {'Content-Type': 'application/json', 'Accept': 'application/json', 'Authorization': 'Bearer '+token }
                response = requests.get(url=urlExposed, headers=my_headers, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
            if response.status_code == 200:
                if federatedDeployment == True:
                    data = response.json()
                    exposedItemsList = data["items"]
                else:
                    data = response.json()["data"]
                    exposedItemsList = data["exposedItemsList"]

                # print(json.dumps(data, indent=2))
                # print(json.dumps(exposedItemsList, indent=2))

                self.appName = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_NAME)
                self.appAcronym = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_ACRONYM)
                appSnapshotName = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_SNAPSHOT_NAME)
                strUseTip = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_SNAPSHOT_USE_TIP)
                processNames = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_NAMES)
                if not processNames:
                    logging.error("Error, BAW_PROCESS_NAMES is not configured, no process can be selected.")
                self.appProcessNames = processNames.split(",") if processNames else []
                useTip = False
                if strUseTip != None:
                    if strUseTip.lower() == "true":
                        useTip = True
                else:
                    logging.error("Error, invalid 'tip' value, BAW_PROCESS_APPLICATION_SNAPSHOT_USE_TIP must be one of 'true' or 'false'. Quitting now")
                    if environment != None:
                        environment.runner.quit()

                if appSnapshotName == None or appSnapshotName == "":
                    appSnapshotName = ""
                    useTip = True
                self.snapshotName = appSnapshotName
                self.tip = useTip

                listOfProcessInfos = []
                for expIt in exposedItemsList:
                    try:
                        snapOk = False

                        # print(">>>>>>>>>>>> ", expIt["processAppName"], expIt["processAppAcronym"], expIt["tip"], useTip, "appSnapshotName="+appSnapshotName)

                        if self.appName == expIt["processAppName"] and self.appAcronym == expIt["processAppAcronym"]: 

                            # print(json.dumps(expIt, indent=2))

                            if appSnapshotName == "" and useTip == True and expIt["tip"] == True:                                
                                snapOk = True
                            else:
                                if appSnapshotName == expIt["snapshotName"]:
                                    # if useTip: 
                                    #    if expIt["tip"].lower() == "true":
                                    snapOk = True
                            # print("==== snapOk: ", snapOk)
                            if snapOk == True:
                                if self.appId == None:
                                    self.appId = expIt["processAppID"] 
                                processName = expIt["display"]                   
                                bpdId = expIt["itemID"]     
                                startUrl = expIt["startURL"]
                                for pn in self.appProcessNames:
                                    if pn == processName:                                                                                                        
                                        listOfProcessInfos.append( bpmSys.BpmExposedProcessInfo(self.appName, self.appAcronym, self.snapshotName, self.tip, processName, self.appId, bpdId, startUrl) )
                                        logging.info("Added process name [%s] from app[%s, %s, %s] appId [%s] itemId [%s]", processName, self.appName, self.appAcronym, self.snapshotName, self.appId, expIt["itemID"])                                     
                    except KeyError:
                        pass

                if len(listOfProcessInfos) == 0:
                    logging.error("Error looking for application [%s] [%s], configured snapshot '%s' not present or not activated or not available as tip. Use empty value in BAW_PROCESS_APPLICATION_SNAPSHOT_NAME to run against the Tip. Or BAW_POWER_USER_NAME has not sufficient grants to eccess exposed processes, quitting now.", self.appName, self.appAcronym, appSnapshotName)
                    if environment != None:
                        environment.runner.quit()

                for appProcInfo in listOfProcessInfos:
                    self.addProcessInfos(appProcInfo.getKey(), appProcInfo)
            else:
                contextName = "LoadProcessInstancesInfos"
                js = {}
                try:
                    js = response.json()
                except Exception:
                    logging.error("%s status code: %s, empty/not-valid json content", contextName, response.status_code)
                logging.debug("%s status code: %s", contextName, response.status_code)
                if response.status_code >= 300:
                    try:
                        bpmErrorMessage = js["Data"]["errorMessage"]
                        logging.error("%s error, message [%s]", contextName, bpmErrorMessage)
                    except (KeyError, TypeError):
                        logging.error("%s error, response did not contain expected key 'Data', 'errorMessage'", contextName)
        else:
            logging.error("Login failed for user [%s], terminating...", userName)
            if environment != None:
                environment.runner.quit()
            
        return token
    
    def loadExposedItemsForUser(self, bpmEnvironment : bpmEnv.BpmEnvironment, processInfo: bpmSys.BpmExposedProcessInfo, user):
        """Check whether the process is exposed (startable) for a user.

        The exposed items are downloaded only once for each user and process, the positive result is cached. The status code and text of an unsuccessful response are printed on the standard output.

        Args:
            bpmEnvironment (bawEnv.BpmEnvironment): Environment providing the server URLs.
            processInfo (bawSys.BpmExposedProcessInfo): Process to look for.
            user (locust.User): Virtual user, providing 'userCreds' (with getName()), 'cookieTraditional' and 'authorizationBearerToken'.
        Returns:
            bool: True if the process is exposed for the user, False otherwise (including an unsuccessful response).
        Raises:
            requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) of the request.
            ValueError: if a 200 response body is not valid JSON.
            KeyError: if a 200 response lacks the expected keys.
            AttributeError: if the user does not provide the expected attributes.
            TypeError: if the user is not logged in (missing bearer token) or the process key cannot be built.
        """
        # the exposed items are downloaded only once for each user and process
        cacheKey = (user.userCreds.getName(), processInfo.getKey())
        if cacheKey in self.exposedForUserCache:
            return True

        forMe = False
        response = None
        hostUrl = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_HOST), False)
        baseUri = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_URI_SERVER), False)
        urlExposed = hostUrl+baseUri+"/rest/bpm/wle/v1/exposed/process?excludeProcessStartUrl=false"

        my_headers = None
        if bpmSys._isBawTraditional(bpmEnvironment):
            my_headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
            response = requests.get(url=urlExposed, headers=my_headers, cookies=user.cookieTraditional, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
        else:
            my_headers = {'Content-Type': 'application/json', 'Accept': 'application/json', 'Authorization': 'Bearer '+user.authorizationBearerToken }
            response = requests.get(url=urlExposed, headers=my_headers, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
        
        if response.status_code == 200:
            data = response.json()["data"]
            exposedItemsList = data["exposedItemsList"]
            if exposedItemsList != None:

                for expItem in exposedItemsList:

                    # type: process, ???
                    acrName = expItem.get("processAppAcronym") or ""
                    appName = expItem.get("processAppName") or ""
                    snapName = expItem.get("snapshotName") or ""
                    procName = expItem["display"]
                    tipItem = expItem["tip"]

                    # forza snapshot se configurata tip
                    if processInfo.isTip() and tipItem:
                        snapName = processInfo.getSnapshotName()
                    if appName == processInfo.getAppName() and acrName == processInfo.getAppAcronym() and procName == processInfo.getAppProcessName() and snapName == processInfo.getSnapshotName():
                        forMe = True
                        break

        else:
            print(response.status_code, response.text)

        if forMe:
            self.exposedForUserCache.add(cacheKey)
        return forMe 
