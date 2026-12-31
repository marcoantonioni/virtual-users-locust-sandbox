"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

import bawsys.bawCommandLineManager as clpm
from bawsys import bawEnvironment as bpmEnv
from bawsys import bawTemplateManager as templMgr
import sys, logging, os
from bawsys import bawUtils as bawUtils 

from contextlib import redirect_stdout

#----------------------------------

def generateOutputFileNames(payloadTemplateMgr: templMgr.PayloadTemplateManager, outPath: str):
    """Build the names of the files to generate from the application data of the template manager.

    The names are derived from application name, acronym and snapshot name (dots replaced by underscores, '_tip' or 'tip' appended for tip snapshots) and are placed in the given output directory.

    Args:
        payloadTemplateMgr (bawsys.bawTemplateManager.PayloadTemplateManager): Template manager providing appName, appAcronym, appSnapName and useTip.
        outPath (str): The output directory; a trailing slash is removed and None is treated as empty.
    Returns:
        dict: A dict of str -> str with the keys '_outputNameSchema' (JSON schema file), '_outputNameDataModel' (data model file), '_outputPayloadManager' (payload manager file) and '_outputAssertManager' (assert manager file), all ending with '.py'.
    Raises:
        TypeError: if appName, appAcronym or appSnapName of the template manager is None, or outPath is not a string.
    """
    outNames = {}

    tip = ""
    if payloadTemplateMgr.useTip == True:
        tip = "_tip"
    if payloadTemplateMgr.appSnapName == None or payloadTemplateMgr.appSnapName == "":
        tip = "tip"
    cmnNameSegment = payloadTemplateMgr.appName+"_"+payloadTemplateMgr.appAcronym+"_"+payloadTemplateMgr.appSnapName+tip
    fName = "payloadManager_"+cmnNameSegment
    fAssertName = "assertManager_"+cmnNameSegment
    fName = fName.replace(".","_")
    fAssertName = fAssertName.replace(".","_")
    fNameDataModel = fName+"_DataModel"
    fNameSchema = fName+"_JsonSchema"
 
    outPath = bawUtils.removeSlash(outPath, False)        

    outNames["_outputNameSchema"] = outPath+"/"+fNameSchema+".py"
    outNames["_outputNameDataModel"] = outPath+"/"+fNameDataModel+".py"
    outNames["_outputPayloadManager"] = outPath+"/"+fName+".py"   
    outNames["_outputAssertManager"] = outPath+"/"+fAssertName+".py"   

    return outNames

def writePayloadManagerTemplate(payloadTemplateMgr, _outputPayloadManager, _outputNameDataModel):
    """Write the payload manager source file from the TEMPLATE_PAYLOAD_MANAGER.yp template.

    The output starts with a header comment with the application data and the name of the data model file, followed by the content of the template './bawsys/TEMPLATE_PAYLOAD_MANAGER.yp' (relative to the current directory). An existing output file is overwritten.

    Args:
        payloadTemplateMgr (bawsys.bawTemplateManager.PayloadTemplateManager): Template manager providing appName, appAcronym, appSnapName and appSnapTip.
        _outputPayloadManager (str): Path of the payload manager file to write.
        _outputNameDataModel (str): Path of the data model file, only written in the header comment.
    Returns:
        None
    Raises:
        OSError: if the output file or the template file cannot be opened, read or written (for example FileNotFoundError).
        TypeError: if a path is None or appName, appAcronym or appSnapName is None.
        UnicodeError: if the template content cannot be decoded or encoded.
    """
    templateName = "./bawsys/TEMPLATE_PAYLOAD_MANAGER.yp"

    with open(_outputPayloadManager, 'w') as f1, open(templateName, 'r') as f2:
        f1.write("# ==================================\n")
        f1.write("# Python code for payload manager\n# Application ["+payloadTemplateMgr.appName+"] Acronym ["+payloadTemplateMgr.appAcronym+"] Snapshot ["+payloadTemplateMgr.appSnapName+"] Tip ["+str(payloadTemplateMgr.appSnapTip)+"]\n")
        f1.write("# Application data model generated in file: "+_outputNameDataModel+"\n")
        f1.write("# ==================================\n\n")

        # appending the contents of the second file to the first file
        f1.write(f2.read())

def writeAssertManagerTemplate(payloadTemplateMgr, _outputAssertManager):
    """Write the assert manager source file from the TEMPLATE_ASSERT_MANAGER.yp template.

    The output starts with a header comment with the application data, followed by the content of the template './bawsys/TEMPLATE_ASSERT_MANAGER.yp' (relative to the current directory). An existing output file is overwritten.

    Args:
        payloadTemplateMgr (bawsys.bawTemplateManager.PayloadTemplateManager): Template manager providing appName, appAcronym, appSnapName and appSnapTip.
        _outputAssertManager (str): Path of the assert manager file to write.
    Returns:
        None
    Raises:
        OSError: if the output file or the template file cannot be opened, read or written (for example FileNotFoundError).
        TypeError: if the path is None or appName, appAcronym or appSnapName is None.
        UnicodeError: if the template content cannot be decoded or encoded.
    """
    templateName = "./bawsys/TEMPLATE_ASSERT_MANAGER.yp"

    with open(_outputAssertManager, 'w') as f1, open(templateName, 'r') as f2:
        f1.write("# ==================================\n")
        f1.write("# Python code for assert manager\n# Application ["+payloadTemplateMgr.appName+"] Acronym ["+payloadTemplateMgr.appAcronym+"] Snapshot ["+payloadTemplateMgr.appSnapName+"] Tip ["+str(payloadTemplateMgr.appSnapTip)+"]\n")
        f1.write("# ==================================\n\n")

        # appending the contents of the second file to the first file
        f1.write(f2.read())

def filesExists(fileNames):
    """Check if at least one of the given files exists.

    Args:
        fileNames (list[str]): The paths to check.
    Returns:
        bool: True if at least one path exists, False if none exists (or the list is empty).
    Raises:
        TypeError: if fileNames is not iterable or contains values that are not valid paths (for example None).
    """
    return any(os.path.exists(f) for f in fileNames)

def generateCodeFromTemplates(argv):
    """Generate the Python code (data model, payload manager, assert manager and JSON schema) of a BAW application.

    Options: -e/--environment environment file, -o/--output output file or directory, -a/--autoname generate the file names automatically, -f/--force overwrite existing files. Without output the code is printed to stdout. If the output is a directory or does not exist the names are generated automatically, if it is an existing file they are not. Existing files are not overwritten unless -f is given (an error is printed and the process terminates). If the arguments are not valid, or argv is None, a usage message is printed.

    Args:
        argv (list): The command line arguments (without the script name), or None.
    Returns:
        None
    Raises:
        SystemExit: if the output combination is wrong or the output files already exist and -f is not used.
        TypeError: if the environment file (-e) is not given or a required value is None.
        OSError: if the environment file, a template or an output file cannot be opened, read or written.
        requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) while reading the application model.
        ValueError: if a server response is not valid JSON.
        KeyError: if a server response lacks the expected keys.
    """
    ok = False
    if argv != None:
        bpmEnvironment : bpmEnv.BpmEnvironment = bpmEnv.BpmEnvironment()
        cmdLineMgr = clpm.CommandLineParamsManager()
        cmdLineMgr.builDictionary(argv, "e:o:af", ["environment=", "output=", "autoname=", "force="])
        if cmdLineMgr.isExit() == False:
            ok = True
            _fullPathBawEnv = cmdLineMgr.getParam("e", "environment")
            _outputPayloadManager = cmdLineMgr.getParam("o", "output")
            _outputAutoName = cmdLineMgr.getParam("a", "autoname")
            _forceOverwrite = cmdLineMgr.getParam("f", "force")
            
            if _outputPayloadManager == None:
                _outputPayloadManager = ""
            else:
                if os.path.isdir(_outputPayloadManager):  
                    _outputAutoName = True 
                elif os.path.isfile(_outputPayloadManager):
                    _outputAutoName = False
                elif os.path.exists(_outputPayloadManager) == False:
                    _outputAutoName = True
                else:
                    print("Wrong combination for output and autonaming")
                    sys.exit()                

            bpmEnvironment.loadEnvironment(_fullPathBawEnv)
            bpmEnvironment.dumpValues()
            payloadTemplateMgr = templMgr.PayloadTemplateManager(bpmEnvironment)
            if payloadTemplateMgr.loggedIn == True:
                print("Working...")
                payloadTemplateMgr.generateTemplates(bpmEnvironment)

                redirectOutput = False
                outName = "stdout"
                _outputNameSchema = "stdout"
                _outputNameDataModel = "stdout"
                _outputAssertManager = "stdout"
                if len(_outputPayloadManager) > 0:
                    redirectOutput = True
                    if _outputAutoName == True:
                        outNames = generateOutputFileNames(payloadTemplateMgr, _outputPayloadManager)
                        _outputPayloadManager = outNames["_outputPayloadManager"] 
                        _outputNameSchema = outNames["_outputNameSchema"]
                        _outputNameDataModel = outNames["_outputNameDataModel"]
                        _outputAssertManager = outNames["_outputAssertManager"]

                    outName = _outputPayloadManager
                print("Generating Python code for payload manager to "+outName+" and "+_outputAssertManager+"\n# Application ["+payloadTemplateMgr.appName+"] Acronym ["+payloadTemplateMgr.appAcronym+"] Snapshot ["+payloadTemplateMgr.appSnapName+"] Tip ["+str(payloadTemplateMgr.appSnapTip)+"]")
                if redirectOutput:
                    if _forceOverwrite == None:
                        if filesExists([_outputNameDataModel, _outputPayloadManager, _outputAssertManager, _outputNameSchema]):
                            print("ERROR, files already exixts ! Use -f to force overwrite")
                            sys.exit()

                    print("Ouput DataModel to file ", _outputNameDataModel)
                    with open(_outputNameDataModel, 'w') as f, redirect_stdout(f):
                        payloadTemplateMgr.printDataTypes()

                    print("Ouput PayloadManager to file ", _outputPayloadManager)
                    writePayloadManagerTemplate(payloadTemplateMgr, _outputPayloadManager, _outputNameDataModel)

                    print("Ouput AssertManager to file ", _outputAssertManager)
                    writeAssertManagerTemplate(payloadTemplateMgr, _outputAssertManager)

                    print("Ouput JSON Schema to file ", _outputNameSchema)
                    with open(_outputNameSchema, 'w') as fs, redirect_stdout(fs):
                        payloadTemplateMgr.printSchemaDataTypes()
                else:
                    payloadTemplateMgr.printDataTypes()
                    payloadTemplateMgr.printSchemaDataTypes()
    if ok == False:
        print("Wrong arguments, use -e param to specify environment file")

def main(argv):
    """Entry point of the script: set the log level to INFO and generate the code from the templates.

    Args:
        argv (list): The command line arguments (without the script name), see generateCodeFromTemplates().
    Returns:
        None
    Raises:
        BaseException: any exception raised by generateCodeFromTemplates(), for example SystemExit, OSError, TypeError, KeyError, ValueError or requests.exceptions.RequestException.
    """
    logger = logging.getLogger('root')
    logger.setLevel(logging.INFO)    
    generateCodeFromTemplates(argv)

if __name__ == "__main__":
    main(sys.argv[1:])
