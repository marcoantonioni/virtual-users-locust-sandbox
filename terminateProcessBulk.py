"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

import bawsys.bawBulkProcessOperations as bulkOps
import bawsys.bawCommandLineManager as clpm
from bawsys import bawEnvironment as bawEnv
import sys, logging

#----------------------------------

def terminateProcessInstances(argv):
    """Terminate the active process instances of the BAW application from the command line arguments.

    Option: -e/--environment environment file. The operation is performed with the bulk REST API of the power user; if the login fails nothing is done. If the arguments are not valid, or argv is None, a usage message is printed.

    Args:
        argv (list): The command line arguments (without the script name), or None.
    Returns:
        None
    Raises:
        TypeError: if the environment file (-e) is not given or the process application acronym is not configured.
        OSError: if the environment file cannot be opened or read.
        requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout).
        ValueError: if a server response is not valid JSON.
        KeyError: if a server response lacks the expected keys.
        AttributeError: if the power user credentials are not configured.
        UnicodeEncodeError: if the credentials cannot be encoded as latin1 in traditional mode.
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
            bulkOpsMgr = bulkOps.BpmProcessBulkOpsManager(bpmEnvironment)
            bulkOpsMgr.terminateInstances()
    if ok == False:
        print("Wrong arguments, use -e param to specify environment file")

def main(argv):
    """Entry point of the script: set the log level to INFO and terminate the process instances.

    Args:
        argv (list): The command line arguments (without the script name), see terminateProcessInstances().
    Returns:
        None
    Raises:
        Exception: any exception raised by terminateProcessInstances(), for example TypeError, OSError, KeyError, ValueError or requests.exceptions.RequestException.
    """
    logger = logging.getLogger('root')
    logger.setLevel(logging.INFO)    
    terminateProcessInstances(argv)

if __name__ == "__main__":
    main(sys.argv[1:])
