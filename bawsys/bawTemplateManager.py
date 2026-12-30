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
    def __init__(self, dtName: str, dtId: str, snapId: str, appId: str, properties):
        self.dtName : str = dtName
        self.dtId : str = dtId
        self.dtSnapId : str = snapId
        self.appId : str = appId
        self.properties : str = properties
        self.templateBuilt = False
        self.dtTypeTemplate = '{"varName":{}}'
        self.dtSchemaTypeTemplate = ''

    def getClassRefKey(self):
        return self.dtId+"/"+self.dtSnapId

    def buildClassRefKey(self, pdtId, pdtSnapId):
        return pdtId+"/"+pdtSnapId


    # JSON schema type for each BAW type class (default: object)
    _SCHEMA_TYPES = {"String": "string", "Boolean": "boolean", "Integer": "integer",
                     "Decimal": "number", "Date": "string", "Time": "string"}

    # default value in the python template for each BAW type class (default: empty string)
    _DEFAULT_VALUES = {"Boolean": "False", "Integer": "0", "Decimal": "0.0", "Date": "None", "Time": "None"}

    def _buildAttributes(self, dataTypeTemplatesByClassRef: dict, buildAttribute):
        """
        Builds the attributes of the data type, returns the list of attributes
        and the list of the descriptions of the referenced types.
        """
        referencedTypes = []
        attribs = []
        for prop in self.properties:
            pName = prop["name"]
            referencedType: DataTypeTemplate = None

            try:
                pClassRef = prop["typeClassRef"]
                if pClassRef != None:
                    pClasSnapId = prop["typeClassSnapshotId"]
                    referencedType = dataTypeTemplatesByClassRef[self.buildClassRefKey(pClassRef, pClasSnapId)]
            except KeyError:
                pass

            referencedTypeName = None
            if referencedType != None:
                referencedTypeName = referencedType.dtName
                referencedTypes.append('\''+pName+'\' of type '+referencedTypeName)
            attribs.append(buildAttribute(pName, prop["typeClass"], prop["isArray"], referencedTypeName))
        return attribs, referencedTypes

    @staticmethod
    def _buildReferences(header: str, referencedTypes):
        return header + "".join('# '+r+"\n" for r in referencedTypes)

    #================================
    # Schema

    def buildJsonArributeForSchema(self, pName: str, pClass: str, pIsArr: bool, referencedTypeName: str):
        attrType = self._SCHEMA_TYPES.get(pClass, "object")

        if referencedTypeName != None:
            attrType = "object"

        if pIsArr == True:
            return '"'+pName+'": {"type": "array", "items": { "type": "'+attrType+'" }}'
        return '"'+pName+'": {"type": "'+attrType+'"}'

    def builTemplateForSchema(self, dataTypeTemplatesByClassRef: dict):
        attribList, referencedTypes = self._buildAttributes(dataTypeTemplatesByClassRef, self.buildJsonArributeForSchema)
        attribs = ", ".join(attribList)
        refs = self._buildReferences("#==========================\n# Create Json schema for "+self.dtName+" json type\n", referencedTypes)
        self.dtSchemaTypeTemplate = refs+'jschema_'+self.dtName+'= {\n    "name": "'+self.dtName+'",\n    "properties": {\n        '+attribs.replace("}, ","},\n        ")+'},\n    "additionalProperties": False\n}'

    #================================

    def buildJsonArribute(self, pName: str, pClass: str, pIsArr: bool, referencedTypeName: str):
        attrVal = self._DEFAULT_VALUES.get(pClass, '""')

        if referencedTypeName != None:
            attrVal = '{}'

        if pIsArr == True:
            return '"'+pName+'": []'
        return '"'+pName+'": '+attrVal

    def builTemplate(self, dataTypeTemplatesByClassRef: dict):
        self.templateBuilt = True
        attribList, referencedTypes = self._buildAttributes(dataTypeTemplatesByClassRef, self.buildJsonArribute)
        attribs = ", ".join(attribList)
        refs = self._buildReferences("#==========================\n# Create "+self.dtName+" json object\n", referencedTypes)
        self.dtTypeTemplate = refs+'def new'+self.dtName+'():\n    return {'+attribs+'}'

class PayloadTemplateManager:

    def __init__(self, bpmEnvironment : bpmEnv.BpmEnvironment):
        self.dataTypeTemplates = dict()
        self.dataTypeTemplatesByClassRef = dict()
        self.appAcronym = None
        self.appName = None
        self.appSnapName = None 
        self.appSnapTip = None
        self.useTip = False

        self.loggedIn = False
        self.authorizationBearerToken : str = None
        self.cookieTraditional = None
        self.bpmEnvironment = bpmEnvironment
        self._headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}

        userName = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_POWER_USER_NAME)
        userPassword = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_POWER_USER_PASSWORD)
        runningTraditional = bawSys._isBawTraditional(bpmEnvironment)
        if runningTraditional == True:
            self.cookieTraditional = bawSys._loginTraditional(self.bpmEnvironment, userName, userPassword)
            if self.cookieTraditional != None:
                self.loggedIn = True
        else:
            self.authorizationBearerToken = bawSys._loginZen(self.bpmEnvironment, userName, userPassword)
            if self.authorizationBearerToken != None:
                self.loggedIn = True

        if self.loggedIn == True:
            if runningTraditional == False:
                self._headers['Authorization'] = 'Bearer '+self.authorizationBearerToken
            else:
                self._headers['Authorization'] = bawUtils._basicAuthHeader(userName, userPassword)

    def buildDataTypeTemplates(self, hostUrl, baseUri, dtName, dtId, snapId, appId):

        if baseUri == None:
            baseUri = ""
        uriBaseRest = baseUri+"/rest/bpm/wle/v1"

        uriData = dtId+"?snapshotId="+snapId+"&processAppId="+appId
        urlDataType = hostUrl+uriBaseRest+"/businessobject/"+uriData

        response = requests.get(url=urlDataType, headers=self._headers, verify=False)
        if response.status_code == 200:
            data = response.json()["data"]
            properties = data["properties"]
            dtTempl = DataTypeTemplate(dtName, dtId, snapId, appId, properties)
            self.dataTypeTemplates[dtName] = dtTempl            
            self.dataTypeTemplatesByClassRef[dtTempl.getClassRefKey()] = dtTempl

    def getModel(self, bpmEnvironment : bpmEnv.BpmEnvironment):
        bpmExposedProcessManager : bpmExpProcs.BpmExposedProcessManager = bpmExpProcs.BpmExposedProcessManager()
        bpmExposedProcessManager.LoadProcessInstancesInfos(self.bpmEnvironment, None)
        appId = bpmExposedProcessManager.getAppId()
        hostUrl : str = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_HOST), False)
        baseUri : str = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_URI_SERVER), False)

        self.appAcronym : str = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_ACRONYM)
        self.appName : str = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_NAME)
        self.appSnapName : str = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_SNAPSHOT_NAME)
        self.appSnapTip : str = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_SNAPSHOT_USE_TIP)
        self.useTip = False
        if self.appSnapTip != None and self.appSnapTip.lower() == "true":
            self.useTip = True
        if self.appSnapName == None or self.appSnapName == "":
            self.useTip = True

        if baseUri == None:
            baseUri = ""
        uriBaseRest = baseUri+"/rest/bpm/wle/v1"


        # legge applicazioni
        applicationInfo : bawSys.ApplicationInfo = None
        urlApps = hostUrl+uriBaseRest+"/processApps"
        response = requests.get(url=urlApps, headers=self._headers, verify=False)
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

            response = requests.get(url=urlAssetts, headers=self._headers, verify=False)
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
        for dtName in self.dataTypeTemplates.keys():
            dtTemplate : DataTypeTemplate = self.dataTypeTemplates[dtName]
            dtTemplate.builTemplate(self.dataTypeTemplatesByClassRef)

    def buildTypeTemplateForSchema(self):
        for dtName in self.dataTypeTemplates.keys():
            dtTemplate : DataTypeTemplate = self.dataTypeTemplates[dtName]
            dtTemplate.builTemplateForSchema(self.dataTypeTemplatesByClassRef)

    def generateTemplates(self, bpmEnvironment : bpmEnv.BpmEnvironment):
        # load all data types, add in allDataTypes dict using boId+boSnapId key
        self.getModel(bpmEnvironment)
        # build data type template
        self.buildTypeTemplate()
        self.buildTypeTemplateForSchema()

    def printDataTypes(self):
        indent = False
        print("# ==================================")
        print("# Python code for data model objects\n# Application ["+self.appName+"] Acronym ["+self.appAcronym+"] Snapshot ["+self.appSnapName+"] Tip ["+str(self.useTip)+"]")
        print("# ==================================\n")
        for dtName in self.dataTypeTemplates.keys():
            dtTemplate : DataTypeTemplate = self.dataTypeTemplates[dtName]
            payloadTemplate = dtTemplate.dtTypeTemplate            
            print(payloadTemplate+"\n\n")

    def printSchemaDataTypes(self):
        indent = False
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
    
