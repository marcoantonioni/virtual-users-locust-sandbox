"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

import logging, json

class RestResponseManager:
    contextName = None
    response = None
    userName = None
    bpmTask = None
    ignoreCodes = None
    js = None

    def __init__(self, contextName, response, userName, bpmTask, ignoreCodes):

        self.contextName = contextName
        self.response = response
        self.userName = userName
        self.bpmTask = bpmTask
        self.ignoreCodes = ignoreCodes
        self.js = {}
        self.isJsObj = False
        try:
            self.js = response.json()
            
            # print(json.dumps(self.js, indent=2))
            
            self.isJsObj = True
        except Exception:
            logging.error("%s, user %s, status code [%s], error text [%s], empty/not-valid json content", contextName, userName, response.status_code, response.text)

        if logging.getLogger().isEnabledFor(logging.DEBUG):
            logging.debug("%s status code: %s", contextName, response.status_code)
        if response.status_code >= 300:
            # ignore codes in list
            ignoreCode = response.status_code in ignoreCodes
            if ignoreCode:
                response.success()
            taskId = ""
            taskSubject = ""
            taskData = None
            if self.bpmTask != None:
                taskId = self.bpmTask.getId()
                taskSubject = self.bpmTask.getSubject()
                taskData = self.bpmTask.getTaskData()
            data = None
            bpmErrorMessage = self.response.text
            if self.isJsObj == True:
                try:
                    try:
                        data = self.js["Data"]
                        bpmErrorMessage = data["errorMessage"]
                    except KeyError:
                        pass

                    if ignoreCode == False:
                        logging.error("%s error, user %s, task %s, subject '%s', status %d, error %s", self.contextName, self.userName, taskId, taskSubject, self.response.status_code, bpmErrorMessage)
                        if taskData != None:
                            logging.error("%s error, user %s, task %s, payload %s", self.contextName, self.userName, taskId, json.dumps(taskData))

                except KeyError:
                    logging.error("%s error, user %s, task %s, subject '%s', response did not contain expected key 'Data', 'errorMessage'", self.contextName, self.userName, taskId, taskSubject)
                    self.response.failure("Response did not contain expected key 'Data', 'errorMessage'")

    def getJson(self):
        return self.js
    
    def getStatusCode(self):
        return self.response.status_code
    
    def getObject(self, key: str):
        try:
            if self.isJsObj == True:
                return self.js[key]
            else:
                return None
        except KeyError:
            logging.error("%s error, user %s, response did not contain expected key '%s'", self.contextName, self.userName, key)
            self.response.failure("Response did not contain expected key '"+key+"'")
        return None
    
