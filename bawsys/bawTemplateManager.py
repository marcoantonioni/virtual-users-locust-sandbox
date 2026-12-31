"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

import requests, json, logging, sys
import bawsys.bawEnvironment as bpmEnv
import bawsys.bawSystem as bawSys
import bawsys.bawUtils as bawUtils
import bawsys.bawExposedProcessManager as bpmExpProcs

class DataTypeTemplate:
    """Template generator for a BAW business object, producing Python factory and JSON schema code.

    Attributes:
        SCHEMA_TYPES (dict): Mapping from BAW type class names to JSON schema types.
        DEFAULT_VALUES (dict): Mapping from BAW type class names to Python default value expressions.
        dtName (str): Data type name.
        dtId (str): Data type object identifier.
        dtSnapId (str): Snapshot identifier.
        appId (str): Process application identifier.
        properties (list[dict]): Property definitions of the BAW business object.
        templateBuilt (bool): True after builTemplate() has been executed.
        dtTypeTemplate (str): Generated Python factory function code for the data type.
        dtSchemaTypeTemplate (str): Generated JSON schema code for the data type.
    """

    # BAW type class -> JSON schema type (default 'object')
    SCHEMA_TYPES = {"String": "string", "Boolean": "boolean", "Integer": "integer", "Decimal": "number", "Date": "string", "Time": "string"}

    # BAW type class -> python code of the default value (default empty string)
    DEFAULT_VALUES = {"Boolean": "False", "Integer": "0", "Decimal": "0.0", "Date": "None", "Time": "None"}

    def __init__(self, dtName: str, dtId: str, snapId: str, appId: str, properties):
        """Initialize a DataTypeTemplate with business object metadata and properties.

        Args:
            dtName (str): Data type name.
            dtId (str): Data type object identifier.
            snapId (str): Snapshot identifier.
            appId (str): Process application identifier.
            properties (list[dict]): Property definitions of the BAW business object.
        Returns:
            None
        Raises:
            None. (values are only stored)
        """
        self.dtName : str = dtName
        self.dtId : str = dtId
        self.dtSnapId : str = snapId
        self.appId : str = appId
        self.properties : str = properties
        self.templateBuilt = False
        self.dtTypeTemplate = '{"varName":{}}'
        self.dtSchemaTypeTemplate = ''

    def getClassRefKey(self):
        """Build the class reference key for this data type.

        Args:
            None
        Returns:
            str: Key in the form '<dtId>/<dtSnapId>'.
        Raises:
            TypeError: if dtId or dtSnapId is not a string.
        """
        return self.dtId+"/"+self.dtSnapId

    def buildClassRefKey(self, pdtId, pdtSnapId):
        """Build a class reference key from a data type ID and snapshot ID.

        Args:
            pdtId (str): Referenced data type identifier.
            pdtSnapId (str): Referenced snapshot identifier.
        Returns:
            str: Key in the form '<pdtId>/<pdtSnapId>'.
        Raises:
            TypeError: if pdtId or pdtSnapId is not a string.
        """
        return pdtId+"/"+pdtSnapId

    def _resolveProperties(self, dataTypeTemplatesByClassRef: dict):
        """Resolve business object properties and any referenced data type names.

        Args:
            dataTypeTemplatesByClassRef (dict): Mapping of '<dtId>/<dtSnapId>' keys (str) to DataTypeTemplate instances.
        Returns:
            list[tuple]: List of (name, typeClass, isArray, referencedTypeName) tuples, where referencedTypeName is None if the property is not a reference to another data type.
        Raises:
            KeyError: if 'name', 'typeClass', or 'isArray' is missing from a property dict (missing reference keys or unresolved references are caught and ignored).
            TypeError: if self.properties is not iterable or a property entry is not subscriptable.
        """
        resolved = []
        for prop in self.properties:
            referencedType: DataTypeTemplate = None
            try:
                pClassRef = prop["typeClassRef"]
                if pClassRef != None:
                    referencedType = dataTypeTemplatesByClassRef[self.buildClassRefKey(pClassRef, prop["typeClassSnapshotId"])]
            except KeyError:
                pass
            referencedTypeName = None
            if referencedType != None:
                referencedTypeName = referencedType.dtName
            resolved.append((prop["name"], prop["typeClass"], prop["isArray"], referencedTypeName))
        return resolved

    def _buildReferences(self, title: str, resolvedProperties):
        """Build a comment header listing referenced nested data types.

        Args:
            title (str): Header title line.
            resolvedProperties (list[tuple]): Sequence of (name, typeClass, isArray, referencedTypeName) tuples.
        Returns:
            str: Formatted Python comment block describing referenced types.
        Raises:
            TypeError: if title is not a string, resolvedProperties is not iterable, or a referenced field is not a string.
            ValueError: if an entry in resolvedProperties does not unpack into 4 elements.
        """
        refs = "#==========================\n# "+title+"\n"
        for pName, pClass, pIsArr, referencedTypeName in resolvedProperties:
            if referencedTypeName != None:
                refs += '# \''+pName+'\' of type '+referencedTypeName+"\n"
        return refs

    #================================
    # Schema

    def buildJsonArributeForSchema(self, pName: str, pClass: str, pIsArr: bool, referencedTypeName: str):
        """Build a JSON schema property snippet for a single attribute.

        Args:
            pName (str): Property name.
            pClass (str): BAW type class name.
            pIsArr (bool): True if the property is an array.
            referencedTypeName (str): Referenced data type name, or None for primitive/inline types.
        Returns:
            str: JSON schema attribute fragment for the property.
        Raises:
            TypeError: if pName is not a string.
        """
        attrType = self.SCHEMA_TYPES.get(pClass, "object")

        if referencedTypeName != None:
            attrType = "object"

        if pIsArr == True:
            return '"'+pName+'": {"type": "array", "items": { "type": "'+attrType+'" }}'
        return '"'+pName+'": {"type": "'+attrType+'"}'

    def builTemplateForSchema(self, dataTypeTemplatesByClassRef: dict):
        """Generate the JSON schema definition string and store it in dtSchemaTypeTemplate.

        Args:
            dataTypeTemplatesByClassRef (dict): Mapping of '<dtId>/<dtSnapId>' keys (str) to DataTypeTemplate instances.
        Returns:
            None
        Raises:
            KeyError: if a property dict lacks 'name', 'typeClass', or 'isArray'.
            TypeError: if self.properties is not iterable or self.dtName or property names are not strings.
        """
        resolved = self._resolveProperties(dataTypeTemplatesByClassRef)
        attribs = ", ".join([self.buildJsonArributeForSchema(pName, pClass, pIsArr, refName) for pName, pClass, pIsArr, refName in resolved])
        refs = self._buildReferences("Create Json schema for "+self.dtName+" json type", resolved)
        self.dtSchemaTypeTemplate = refs+'jschema_'+self.dtName+'= {\n    "name": "'+self.dtName+'",\n    "properties": {\n        '+attribs.replace("}, ","},\n        ")+'},\n    "additionalProperties": False\n}'

    #================================

    def buildJsonArribute(self, pName: str, pClass: str, pIsArr: bool, referencedTypeName: str):
        """Build a Python dict entry string with a default value for a single attribute.

        Args:
            pName (str): Property name.
            pClass (str): BAW type class name.
            pIsArr (bool): True if the property is an array.
            referencedTypeName (str): Referenced data type name, or None for primitive/inline types.
        Returns:
            str: Key-value pair string formatted for a Python dict literal.
        Raises:
            TypeError: if pName is not a string.
        """
        attrVal = self.DEFAULT_VALUES.get(pClass, '""')

        if referencedTypeName != None:
            attrVal = '{}'

        if pIsArr == True:
            return '"'+pName+'": []'
        return '"'+pName+'": '+attrVal

    def builTemplate(self, dataTypeTemplatesByClassRef: dict):
        """Generate the Python factory function code and store it in dtTypeTemplate.

        Sets self.templateBuilt to True.

        Args:
            dataTypeTemplatesByClassRef (dict): Mapping of '<dtId>/<dtSnapId>' keys (str) to DataTypeTemplate instances.
        Returns:
            None
        Raises:
            KeyError: if a property dict lacks 'name', 'typeClass', or 'isArray'.
            TypeError: if self.properties is not iterable or self.dtName or property names are not strings.
        """
        self.templateBuilt = True
        resolved = self._resolveProperties(dataTypeTemplatesByClassRef)
        attribs = ", ".join([self.buildJsonArribute(pName, pClass, pIsArr, refName) for pName, pClass, pIsArr, refName in resolved])
        refs = self._buildReferences("Create "+self.dtName+" json object", resolved)
        self.dtTypeTemplate = refs+'def new'+self.dtName+'():\n    return {'+attribs+'}'

class PayloadTemplateManager:
    """Manager that fetches BAW process application data types and builds payload and schema templates.

    Attributes:
        dataTypeTemplates (dict): DataTypeTemplate instances keyed by data type name (str).
        dataTypeTemplatesByClassRef (dict): DataTypeTemplate instances keyed by '<dtId>/<dtSnapId>' (str).
        appAcronym (str): Process application acronym, None until getModel() runs.
        appName (str): Process application name, None until getModel() runs.
        appSnapName (str): Snapshot name, None until getModel() runs.
        appSnapTip (str): Raw BAW_PROCESS_APPLICATION_SNAPSHOT_USE_TIP value, None until getModel() runs.
        useTip (bool): True if the tip snapshot is used.
        bpmEnvironment (bawEnvironment.BpmEnvironment): BAW environment configuration.
        loggedIn (bool): True if power-user login succeeded.
        authorizationBearerToken (str): Zen Bearer token, or None in traditional mode or on failure.
        cookieTraditional (requests.cookies.RequestsCookieJar): Traditional session cookies, or None in Zen mode or on failure.
        _headers (dict): HTTP headers for BAW REST calls, with Authorization set when logged in.
    """

    def __init__(self, bpmEnvironment : bpmEnv.BpmEnvironment):
        """Initialize the template manager and log in as the configured power user.

        Calls bawSystem.loginPowerUser(bpmEnvironment), which performs HTTP authentication requests.

        Args:
            bpmEnvironment (bawEnvironment.BpmEnvironment): Environment configuration object.
        Returns:
            None
        Raises:
            requests.exceptions.RequestException: on network errors during power-user login.
            ValueError: if a login response is not valid JSON in Zen mode.
            KeyError: if a Zen login response lacks the expected token keys.
            AttributeError: if bpmEnvironment is None or power-user credentials are missing in traditional mode.
            UnicodeEncodeError: if credentials cannot be encoded as latin1 in traditional mode.
        """
        self.dataTypeTemplates = dict()
        self.dataTypeTemplatesByClassRef = dict()
        self.appAcronym = None
        self.appName = None
        self.appSnapName = None
        self.appSnapTip = None
        self.useTip = False

        self.bpmEnvironment = bpmEnvironment
        self.loggedIn, self.authorizationBearerToken, self.cookieTraditional, self._headers = bawSys.loginPowerUser(bpmEnvironment)

    def buildDataTypeTemplates(self, hostUrl, baseUri, dtName, dtId, snapId, appId):
        """Fetch a business object definition from BAW and register its DataTypeTemplate.

        Performs an HTTP GET with TLS verification disabled; registers the template in
        dataTypeTemplates and dataTypeTemplatesByClassRef when status is 200.

        Args:
            hostUrl (str): Base host URL without trailing slash.
            baseUri (str): Base server URI without trailing slash.
            dtName (str): Data type name.
            dtId (str): Business object identifier (poId).
            snapId (str): Snapshot identifier.
            appId (str): Process application identifier.
        Returns:
            None
        Raises:
            requests.exceptions.RequestException: on network errors during the GET request.
            ValueError: if a 200 response body is not valid JSON (requests.exceptions.JSONDecodeError).
            KeyError: if 'data' or 'properties' is missing from the 200 JSON response.
            TypeError: if any URL component is not a string.
        """

        uriBaseRest = baseUri+"/rest/bpm/wle/v1"

        uriData = dtId+"?snapshotId="+snapId+"&processAppId="+appId
        urlDataType = hostUrl+uriBaseRest+"/businessobject/"+uriData

        response = requests.get(url=urlDataType, headers=self._headers, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
        if response.status_code == 200:
            data = response.json()["data"]
            properties = data["properties"]
            dtTempl = DataTypeTemplate(dtName, dtId, snapId, appId, properties)
            self.dataTypeTemplates[dtName] = dtTempl
            self.dataTypeTemplatesByClassRef[dtTempl.getClassRefKey()] = dtTempl

    def getModel(self, bpmEnvironment : bpmEnv.BpmEnvironment):
        """Load the process application model and fetch all variable data type definitions from BAW.

        Queries exposed processes, processApps, assets, and business objects via REST. Calls sys.exit()
        if the configured application is not found, and prints errors to stdout on non-200 assets responses.

        Args:
            bpmEnvironment (bawEnvironment.BpmEnvironment): Environment configuration object.
        Returns:
            None
        Raises:
            SystemExit: if the configured application is not found in processApps.
            requests.exceptions.RequestException: on network errors during any HTTP request.
            ValueError: if a response body is not valid JSON (requests.exceptions.JSONDecodeError).
            KeyError: if expected keys are missing from any server JSON response.
            TypeError: if bpmEnvironment is None or required URL/configuration values are not strings.
            AttributeError: if bpmEnvironment lacks expected methods or attributes.
        """
        bpmExposedProcessManager : bpmExpProcs.BpmExposedProcessManager = bpmExpProcs.BpmExposedProcessManager()
        bpmExposedProcessManager.LoadProcessInstancesInfos(self.bpmEnvironment, None)
        appId = bpmExposedProcessManager.getAppId()
        hostUrl : str = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_HOST), False)
        baseUri : str = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_URI_SERVER), False)

        self.appAcronym : str = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_ACRONYM)
        self.appName : str = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_NAME)
        self.appSnapName : str = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_SNAPSHOT_NAME) or ""
        self.appSnapTip : str = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_SNAPSHOT_USE_TIP) or ""
        self.useTip = self.appSnapTip.lower() == "true"
        if self.appSnapName == "":
            self.useTip = True

        uriBaseRest = baseUri+"/rest/bpm/wle/v1"


        # legge applicazioni
        applicationInfo : bawSys.ApplicationInfo = None
        urlApps = hostUrl+uriBaseRest+"/processApps"
        response = requests.get(url=urlApps, headers=self._headers, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
        if response.status_code == 200:
            data = response.json()["data"]
            processAppsList = data["processAppsList"]
            for app in processAppsList:
                if app["shortName"] == self.appAcronym and app["name"] == self.appName:
                    applicationInfo = bawSys.ApplicationInfo(app)
                    break

            if applicationInfo != None:
                # legge assets
                urlAssetts = hostUrl+uriBaseRest+"/assets?processAppId="+applicationInfo.appId

                if self.useTip == False:
                    for appVer in applicationInfo.versions:
                        if appVer.snapName == self.appSnapName and appVer.snapTip == False:
                            urlAssetts += "&snapshotId="+appVer.snapId+"&branchId="+appVer.snapBranchID
                            break
            else:
                logging.error("Error, application not found")
                sys.exit()

            response = requests.get(url=urlAssetts, headers=self._headers, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
            if response.status_code == 200:
                data = response.json()["data"]
                snapshotId = data["snapshotId"]
                dataTypesList = data["VariableType"]
                for dataType in dataTypesList:
                    dtName = dataType["name"]
                    dtId = dataType["poId"]
                    self.buildDataTypeTemplates(hostUrl, baseUri, dtName, dtId, snapshotId, appId)
            else:
                print("ERROR, status code: ", response.status_code)
                print(json.dumps(response.json(), indent = 2))

    def buildTypeTemplate(self):
        """Build the Python factory function template for every registered data type.

        Args:
            None
        Returns:
            None
        Raises:
            KeyError: if a data type property dict lacks 'name', 'typeClass', or 'isArray'.
            TypeError: if a data type's properties are not iterable or required fields are not strings.
        """
        for dtName in self.dataTypeTemplates.keys():
            dtTemplate : DataTypeTemplate = self.dataTypeTemplates[dtName]
            dtTemplate.builTemplate(self.dataTypeTemplatesByClassRef)

    def buildTypeTemplateForSchema(self):
        """Build the JSON schema template for every registered data type.

        Args:
            None
        Returns:
            None
        Raises:
            KeyError: if a data type property dict lacks 'name', 'typeClass', or 'isArray'.
            TypeError: if a data type's properties are not iterable or required fields are not strings.
        """
        for dtName in self.dataTypeTemplates.keys():
            dtTemplate : DataTypeTemplate = self.dataTypeTemplates[dtName]
            dtTemplate.builTemplateForSchema(self.dataTypeTemplatesByClassRef)

    def generateTemplates(self, bpmEnvironment : bpmEnv.BpmEnvironment):
        """Load the data model from BAW and generate Python and JSON schema templates.

        Args:
            bpmEnvironment (bawEnvironment.BpmEnvironment): Environment configuration object.
        Returns:
            None
        Raises:
            SystemExit: if the configured application is not found in getModel().
            requests.exceptions.RequestException: on network errors during HTTP requests.
            ValueError: if a server response is not valid JSON.
            KeyError: if expected keys are missing in server responses or property definitions.
            TypeError: if configuration values or response structures have unexpected types.
            AttributeError: if bpmEnvironment lacks expected methods or attributes.
        """
        # load all data types, add in allDataTypes dict using boId+boSnapId key
        self.getModel(bpmEnvironment)
        # build data type template
        self.buildTypeTemplate()
        self.buildTypeTemplateForSchema()

    def printDataTypes(self):
        """Print generated Python factory function code for all data types to stdout.

        Args:
            None
        Returns:
            None
        Raises:
            TypeError: if appName, appAcronym, appSnapName, or dtTypeTemplate is not a string.
        """
        print("# ==================================")
        print("# Python code for data model objects\n# Application ["+self.appName+"] Acronym ["+self.appAcronym+"] Snapshot ["+self.appSnapName+"] Tip ["+str(self.useTip)+"]")
        print("# ==================================\n")
        for dtName in self.dataTypeTemplates.keys():
            dtTemplate : DataTypeTemplate = self.dataTypeTemplates[dtName]
            payloadTemplate = dtTemplate.dtTypeTemplate
            print(payloadTemplate+"\n\n")

    def printSchemaDataTypes(self):
        """Print generated JSON schema definitions and warlock model factory code to stdout.

        Args:
            None
        Returns:
            None
        Raises:
            TypeError: if appName, appAcronym, appSnapName, or dtSchemaTypeTemplate is not a string.
        """
        print("# ==================================")
        print("# Python code for JSON schema data model objects\n# Application ["+self.appName+"] Acronym ["+self.appAcronym+"] Snapshot ["+self.appSnapName+"] Tip ["+str(self.useTip)+"]")
        print("# ==================================\n")
        print("import warlock, json\n")
        for dtName in self.dataTypeTemplates.keys():
            dtTemplate : DataTypeTemplate = self.dataTypeTemplates[dtName]
            payloadTemplate = dtTemplate.dtSchemaTypeTemplate            
            print(payloadTemplate+"\n")
            print("# ----------------------------------")
            print("# Class definition for "+dtName+"\n# usage samples: youVar = "+dtName+"(), yourVar = "+dtName+"( {...} )")
            print(dtName+" = warlock.model_factory(jschema_"+dtName+")\n\n")
    
