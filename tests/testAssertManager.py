import sys, logging
sys.path.append('.')

import bawsys.bawUniTestScenarioAssertManager as asserts
import bawsys.bawCommandLineManager as clpm
import bawsys.bawEnvironment as bawEnv
import bawsys.bawUtils as bawUtils

#----------------------------------

def testAssertsManager(argv):
    """Run the unit test assertions manager using the environment file given on the command line.

    If the environment defines no asserts manager nothing is executed. If argv is None or the options cannot be parsed, a usage error message is printed. Exceptions raised by the asserts themselves are caught and logged by the ScenarioAssertsManager.

    Args:
        argv (list[str] | None): The command line arguments (without the program name); -e/--environment is the full path of the BAW environment file.
    Returns:
        None
    Raises:
        SystemExit: If the asserts manager module configured in the environment cannot be found or imported (ImportError/ModuleNotFoundError is logged first).
        TypeError: If the -e option is missing (open(None)).
        OSError: If the environment file cannot be opened (e.g. FileNotFoundError).
        AttributeError: If a configuration key required by the environment or the asserts manager is missing (None value).
        sqlite3.Error: If the unit test SQLite database cannot be read.
        Exception: Any error raised while executing the module of the asserts manager at import time (e.g. SyntaxError).
    """
    ok = False
    if argv != None:
        bpmEnvironment : bawEnv.BpmEnvironment = bawEnv.BpmEnvironment()
        cmdLineMgr = clpm.CommandLineParamsManager()
        cmdLineMgr.builDictionary(argv, "e:", ["environment="])
        if cmdLineMgr.isExit() == False:
            ok = True
            _fullPathBawEnv = cmdLineMgr.getParam("e", "environment")
            bpmEnvironment.loadEnvironment(_fullPathBawEnv)
            bpmEnvironment.dumpValues()
            
            dynamicAM = bpmEnvironment.getValue(bpmEnvironment.keyBAW_UNIT_TEST_ASSERTS_MANAGER)
            if dynamicAM != None and dynamicAM != "":
                try:
                    bpmDynamicModuleAsserts = bawUtils.import_module(dynamicAM)
                except (ImportError, ModuleNotFoundError):
                    logging.error("Error module not found [%s]", dynamicAM)
                    sys.exit()

                assertsMgr : asserts.ScenarioAssertsManager = asserts.ScenarioAssertsManager(bpmEnvironment, bpmDynamicModuleAsserts)
                assertsMgr.executeAsserts()

    if ok == False:
        print("Wrong arguments, use -e param to specify environment file")

def main(argv):
    """Script entry point: set up logging and run the asserts manager test.

    Sets the 'root' logger level to INFO and calls testAssertsManager.

    Args:
        argv (list[str]): The command line arguments (without the program name).
    Returns:
        None
    Raises:
        SystemExit: See testAssertsManager (asserts manager module not found).
        TypeError: See testAssertsManager (missing -e option).
        OSError: See testAssertsManager (environment file not accessible).
        AttributeError: See testAssertsManager (missing configuration key).
        sqlite3.Error: See testAssertsManager (database not readable).
    """
    logger = logging.getLogger('root')
    logger.setLevel(logging.INFO)    
    testAssertsManager(argv)

if __name__ == "__main__":
    main(sys.argv[1:])
