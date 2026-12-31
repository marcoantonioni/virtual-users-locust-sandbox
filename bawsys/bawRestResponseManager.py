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
    """Wraps a Locust REST response, parses its JSON body and logs the errors.

    Attributes:
        contextName (str): Name of the operation, used in the log messages.
        response (locust.clients.ResponseContextManager): The response being managed.
        userName (str): Name of the user that performed the request.
        bpmTask (bawTasks.BpmTask): Task related to the request, may be None.
        ignoreCodes (list): HTTP status codes (int) that are not considered failures.
        js (dict): Parsed JSON body of the response, empty dict if it is empty or not valid.
        isJsObj (bool): True if the body was parsed as JSON.
    """

    def __init__(self, contextName, response, userName, bpmTask, ignoreCodes):
        """Parse the response and log the errors of the status code.

        The JSON parsing errors are caught and logged. For a status code >= 300 listed in ignoreCodes the response is marked as successful, otherwise the error message (the 'Data.errorMessage' value of the JSON body if present, or the response text) and the task payload are logged.

        Args:
            contextName (str): Name of the operation, used in the log messages.
            response (locust.clients.ResponseContextManager): Response of the request, with 'status_code', 'text', 'json()' and 'success()'.
            userName (str): Name of the user that performed the request.
            bpmTask (bawTasks.BpmTask): Task related to the request, may be None.
            ignoreCodes (list): HTTP status codes (int) not to be treated as errors.
        Returns:
            None
        Raises:
            AttributeError: if the response does not provide the expected attributes (e.g. success() on a plain requests.Response).
            TypeError: if ignoreCodes is not iterable, or the task data is not JSON serializable.
        """

        self.contextName = contextName
        self.response = response
        self.userName = userName
        self.bpmTask = bpmTask
        self.ignoreCodes = ignoreCodes
        self.js = {}
        self.isJsObj = False
        try:
            self.js = response.json()
            self.isJsObj = True
        except Exception:
            logging.error("%s, user %s, status code [%s], error text [%s], empty/not-valid json content", contextName, userName, response.status_code, response.text)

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
            bpmErrorMessage = self.response.text
            if self.isJsObj == True:
                try:
                    bpmErrorMessage = self.js["Data"]["errorMessage"]
                except (KeyError, TypeError):
                    pass

                if ignoreCode == False:
                    logging.error("%s error, user %s, task %s, subject '%s', status %d, error %s", self.contextName, self.userName, taskId, taskSubject, self.response.status_code, bpmErrorMessage)
                    if taskData != None:
                        logging.error("%s error, user %s, task %s, payload %s", self.contextName, self.userName, taskId, json.dumps(taskData))

    def getJson(self):
        """Return the parsed JSON body of the response.

        Args:
            None
        Returns:
            dict: The parsed JSON body, or an empty dict if the body is empty or not valid JSON.
        Raises:
            None. (plain attribute access)
        """
        return self.js
    
    def getStatusCode(self):
        """Return the HTTP status code of the response.

        Args:
            None
        Returns:
            int: The HTTP status code.
        Raises:
            None. (plain attribute access)
        """
        return self.response.status_code
    
    def getObject(self, key: str):
        """Return the value of a top level key of the JSON body.

        If the key is missing the error is logged and the response is marked as failed.

        Args:
            key (str): Key to look for in the JSON body.
        Returns:
            object: The value of the key, or None if the body is not JSON or the key is missing.
        Raises:
            TypeError: if the parsed JSON body is not a dict (e.g. a list) and cannot be indexed by a string key.
            AttributeError: if the key is missing and the response does not provide failure().
        """
        if self.isJsObj == True:
            try:
                return self.js[key]
            except KeyError:
                logging.error("%s error, user %s, response did not contain expected key '%s'", self.contextName, self.userName, key)
                self.response.failure("Response did not contain expected key '"+key+"'")
        return None
