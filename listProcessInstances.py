"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

import bawsys.bawCommandLineManager as clpm
import bawsys.bawProcessInstanceManager as bawPIM
from bawsys import bawEnvironment as bawEnv
import sys, logging

#----------------------------------

def listProcessInstances(argv):
    """List the process instances of the BAW application from the command line arguments.

    Options: -e/--environment environment file, -s/--status comma separated statuses (for example Active,Completed,Failed,Terminated), -f/--from and -t/--to modification date range in the format YYYY-MM-DDThh:mm:ssZ. For each instance found the process id, the process definition name and the execution state are printed. If the arguments are not valid, or argv is None, a usage message is printed.

    Args:
        argv (list): The command line arguments (without the script name), or None.
    Returns:
        None
    Raises:
        TypeError: if the environment file (-e) is not given or a required configuration value is None.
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
        cmdLineMgr.builDictionary(argv, "e:s:f:t:", ["environment=", "status=", "from=", "to="])
        if cmdLineMgr.isExit() == False:
            ok = True
            _fullPathBawEnv = cmdLineMgr.getParam("e", "environment")
            _status = cmdLineMgr.getParam("s", "status")
            _dateFrom = cmdLineMgr.getParam("f", "from")
            _dateTo = cmdLineMgr.getParam("t", "to")

            bpmEnvironment.loadEnvironment(_fullPathBawEnv)
            bpmEnvironment.dumpValues()

            pim = bawPIM.BpmProcessInstanceManager()
            
            # _status = "Terminated"
            # _status = "Active,Completed,Failed,Terminated"
            # _dateFrom = "2023-04-01T00:00:00Z"
            # _dateTo = "2023-04-30T00:00:00Z"
            listOfInstances = pim.searchProcessInstances(bpmEnvironment, None, _status, _dateFrom, _dateTo)

            if listOfInstances != None:
                for instance in listOfInstances:
                    print("process ", instance.piid, instance.bpdName, instance.executionState)

    if ok == False:
        print("Wrong arguments, use -e 'filename' param to specify environment file, use -s for status Completed,Terminated,Failed, dateFrom and dateTo using format AAAA-MM-DDThh:mm:ssZ")

def main(argv):
    """Entry point of the script: set the log level to INFO and list the process instances.

    Args:
        argv (list): The command line arguments (without the script name), see listProcessInstances().
    Returns:
        None
    Raises:
        Exception: any exception raised by listProcessInstances(), for example TypeError, OSError, KeyError, ValueError or requests.exceptions.RequestException.
    """
    logger = logging.getLogger('root')
    logger.setLevel(logging.INFO)    
    listProcessInstances(argv)

if __name__ == "__main__":
    main(sys.argv[1:])
