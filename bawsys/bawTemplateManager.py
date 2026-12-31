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

    # BAW type class -> JSON schema type (default 'object')
    SCHEMA_TYPES = {"String": "string", "Boolean": "boolean", "Integer": "integer", "Decimal": "number", "Date": "string", "Time": "string"}

    # BAW type class -> python code of the default value (default empty string)
    DEFAULT_VALUES = {"Boolean": "False", "Integer": "0", "Decimal": "0.0", "Date": "None", "Time": "None"}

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

    def _resolveProperties(self, dataTypeTemplatesByClassRef: dict):
        """
        Returns a list of tuples (name, typeClass, isArray, referencedTypeName)
        referencedTypeName is None if the property is not a reference to another data type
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
        refs = "#==========================\n# "+title+"\n" 
        for pName, pClass, pIsArr, referencedTypeName in resolvedProperties:
            if referencedTypeName != None:
                refs += '# \''+pName+'\' of type '+referencedTypeName+"\n"
        return refs

    #================================
    # Schema

    def buildJsonArributeForSchema(self, pName: str, pClass: str, pIsArr: bool, referencedTypeName: str):
        attrType = self.SCHEMA_TYPES.get(pClass, "object")

        if referencedTypeName != None:
            attrType = "object"

        if pIsArr == True:
            return '"'+pName+'": {"type": "array", "items": { "type": "'+attrType+'" }}'
        return '"'+pName+'": {"type": "'+attrType+'"}'

    def builTemplateForSchema(self, dataTypeTemplatesByClassRef: dict):
        resolved = self._resolveProperties(dataTypeTemplatesByClassRef)
        attribs = ", ".join([self.buildJsonArributeForSchema(pName, pClass, pIsArr, refName) for pName, pClass, pIsArr, refName in resolved])
        refs = self._buildReferences("Create Json schema for "+self.dtName+" json type", resolved)
        self.dtSchemaTypeTemplate = refs+'jschema_'+self.dtName+'= {\n    "name": "'+self.dtName+'",\n    "properties": {\n        '+attribs.replace("}, ","},\n        ")+'},\n    "additionalProperties": False\n}'

    #================================

    def buildJsonArribute(self, pName: str, pClass: str, pIsArr: bool, referencedTypeName: str):
        attrVal = self.DEFAULT_VALUES.get(pClass, '""')

        if referencedTypeName != None:
            attrVal = '{}'

        if pIsArr == True:
            return '"'+pName+'": []'
        return '"'+pName+'": '+attrVal

    def builTemplate(self, dataTypeTemplatesByClassRef: dict):
        self.templateBuilt = True
        resolved = self._resolveProperties(dataTypeTemplatesByClassRef)
        attribs = ", ".join([self.buildJsonArribute(pName, pClass, pIsArr, refName) for pName, pClass, pIsArr, refName in resolved])
        refs = self._buildReferences("Create "+self.dtName+" json object", resolved)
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

        self.bpmEnvironment = bpmEnvironment
        self.loggedIn, self.authorizationBearerToken, self.cookieTraditional, self._headers = bawSys.loginPowerUser(bpmEnvironment)

    def buildDataTypeTemplates(self, hostUrl, baseUri, dtName, dtId, snapId, appId):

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
        print("# ==================================")
        print("# Python code for data model objects\n# Application ["+self.appName+"] Acronym ["+self.appAcronym+"] Snapshot ["+self.appSnapName+"] Tip ["+str(self.useTip)+"]")
        print("# ==================================\n")
        for dtName in self.dataTypeTemplates.keys():
            dtTemplate : DataTypeTemplate = self.dataTypeTemplates[dtName]
            payloadTemplate = dtTemplate.dtTypeTemplate            
            print(payloadTemplate+"\n\n")

    def printSchemaDataTypes(self):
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
    
