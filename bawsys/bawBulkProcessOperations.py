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

    def __init__(self, bpmEnvironment : bpmEnv.BpmEnvironment):
        self.bpmEnvironment = bpmEnvironment
        self.loggedIn, self.authorizationBearerToken, self.cookieTraditional, self._headers = bawSys.loginPowerUser(bpmEnvironment)

    def terminateInstances(self):
        if self.loggedIn == True:
            print("Terminating instances...")
            return self._workOnInstances(self.bpmEnvironment, "terminate")
        return None

    def deleteInstances(self, terminate: bool):
        if self.loggedIn == True:
            if terminate == True:
                print("Terminating instances...")
                self._workOnInstances(self.bpmEnvironment, "terminate")
            print("Deleting instances...")
            return self._workOnInstances(self.bpmEnvironment, "delete")
        return None

    def _workOnInstances(self, bpmEnvironment : bpmEnv.BpmEnvironment, action : str):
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

        response = requests.put(url=urlStartInstance, headers=self._headers, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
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
