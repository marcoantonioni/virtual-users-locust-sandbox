"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

from bawsys import bawEnvironment as bpmEnv
from bawsys import bawSystem as bawSys
import requests
from urllib.parse import quote
from bawsys import bawUtils as bawUtils 

requests.packages.urllib3.disable_warnings() 


class BpmProcessBulkOpsManager:
    """Terminates and deletes in bulk the process instances of the configured process application.

    The power user logs in when the manager is created.

    Attributes:
        bpmEnvironment (bawEnv.BpmEnvironment): Environment providing the server URLs and the application acronym.
        loggedIn (bool): True if the power user login succeeded.
        authorizationBearerToken (str): Zen bearer token (None in traditional mode or when the login failed).
        cookieTraditional (requests.cookies.RequestsCookieJar): Cookies of the traditional login (None in Zen mode or when the login failed).
        _headers (dict): REST headers, including the Authorization header when logged in.
    """

    def __init__(self, bpmEnvironment : bpmEnv.BpmEnvironment):
        """Log in with the power user and store the login data.

        Args:
            bpmEnvironment (bawEnv.BpmEnvironment): Environment providing the server URLs and the power user credentials.
        Returns:
            None
        Raises:
            requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) during the login requests.
            ValueError: if a login response is not valid JSON (Zen mode).
            KeyError: if a Zen login response lacks the expected token keys.
            AttributeError: if the power user credentials are not configured (traditional mode).
            UnicodeEncodeError: if the credentials cannot be encoded as latin1 (traditional mode).
        """
        self.bpmEnvironment = bpmEnvironment
        self.loggedIn, self.authorizationBearerToken, self.cookieTraditional, self._headers = bawSys.loginPowerUser(bpmEnvironment)

    def terminateInstances(self):
        """Terminate the active, failed and suspended instances of the process application.

        Nothing is done if the login failed. Progress and results are printed on the standard output.

        Args:
            None
        Returns:
            None
        Raises:
            requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) of the bulk request.
            ValueError: if a 200 response body is not valid JSON.
            KeyError: if a 200 response lacks the expected keys.
            TypeError: if the application acronym is not configured.
        """
        if self.loggedIn == True:
            print("Terminating instances...")
            return self._workOnInstances(self.bpmEnvironment, "terminate")
        return None

    def deleteInstances(self, terminate: bool):
        """Delete the completed and terminated instances of the process application.

        Nothing is done if the login failed. Progress and results are printed on the standard output.

        Args:
            terminate (bool): If True the active, failed and suspended instances are terminated before the deletion.
        Returns:
            None
        Raises:
            requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) of the bulk requests.
            ValueError: if a 200 response body is not valid JSON.
            KeyError: if a 200 response lacks the expected keys.
            TypeError: if the application acronym is not configured.
        """
        if self.loggedIn == True:
            if terminate == True:
                print("Terminating instances...")
                self._workOnInstances(self.bpmEnvironment, "terminate")
            print("Deleting instances...")
            return self._workOnInstances(self.bpmEnvironment, "delete")
        return None

    def _workOnInstances(self, bpmEnvironment : bpmEnv.BpmEnvironment, action : str):
        """Apply a bulk action to the instances of the process application through the REST API.

        The statuses involved depend on the action ('terminate': Active, Failed, Suspended; otherwise: Completed, Terminated). The number of succeeded and failed instances, or the status code and text of an unsuccessful response, are printed on the standard output.

        Args:
            bpmEnvironment (bawEnv.BpmEnvironment): Environment providing the base host, the base URI and the application acronym.
            action (str): Bulk action, 'terminate' or 'delete'.
        Returns:
            None
        Raises:
            requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) of the PUT request.
            ValueError: if a 200 response body is not valid JSON.
            KeyError: if a 200 response lacks the expected keys ('status', 'data', 'succeeded', 'failed').
            TypeError: if the application acronym is not configured.
        """
        hostUrl : str = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_HOST), False)
        appProcessAcronym = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_ACRONYM)
        baseUri = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_URI_SERVER), False)

        part1="action="+action+"&searchFilterScope=Both&projectFilter="+quote(appProcessAcronym, safe="")
        if action == "terminate":
            part2="&statusFilter=Active%2CFailed%2CSuspended"
        else:
            part2="&statusFilter=Completed%2CTerminated"
        queryParts = part1+part2

        uriBaseRest = baseUri+"/rest/bpm/wle/v1"

        urlStartInstance = hostUrl+uriBaseRest+"/process/bulkWithFilters?"+queryParts

        response = requests.put(url=urlStartInstance, headers=self._headers, verify=False, timeout=(5, bawUtils.LONG_HTTP_TIMEOUT))
        if response.status_code == 200:
            jsObj = response.json()
            if jsObj["status"] == "200":
                data = jsObj["data"]
                print("Instances elaborated", data["succeeded"])
                print("Instances failed", data["failed"])
                print("")
        else:
            print(response.status_code)
            print(response.text)                
        return None
