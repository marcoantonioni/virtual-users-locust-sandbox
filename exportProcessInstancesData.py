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
from bawsys import bawUtils as bawUtilities
import sys, logging

#----------------------------------


def exportProcessInstancesData(argv):
    """Export the process instances data of the BAW application from the command line arguments.

    Options: -e/--environment environment file, -s/--status comma separated statuses, -f/--from and -t/--to modification date range in the format YYYY-MM-DDThh:mm:ssZ, -n/--name process definition name filter, -o/--output output file. The instances with their variables are written as JSON to the output file, or printed to stdout if no output file is given. If the arguments are not valid, or argv is None, a usage message is printed.

    Args:
        argv (list): The command line arguments (without the script name), or None.
    Returns:
        None
    Raises:
        TypeError: if the environment file (-e) is not given or a required configuration value is None.
        OSError: if the environment file cannot be opened or read, or the output file cannot be written.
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
        cmdLineMgr.builDictionary(argv, "e:s:f:t:n:o:", ["environment=", "status=", "from=", "to=", "name=", "output="])
        if cmdLineMgr.isExit() == False:
            ok = True
            _fullPathBawEnv = cmdLineMgr.getParam("e", "environment")
            _status = cmdLineMgr.getParam("s", "status")
            _dateFrom = cmdLineMgr.getParam("f", "from")
            _dateTo = cmdLineMgr.getParam("t", "to")
            _bpdName = cmdLineMgr.getParam("n", "name")
            _fullPathNameOutput = cmdLineMgr.getParam("o", "output")

            bpmEnvironment.loadEnvironment(_fullPathBawEnv)
            bpmEnvironment.dumpValues()

            pim = bawPIM.BpmProcessInstanceManager()
            listOfInstances = pim.exportProcessInstancesData(bpmEnvironment, _bpdName, _status, _dateFrom, _dateTo) or []
            bawUtilities._writeOutScenarioInstances(listOfInstances, _fullPathNameOutput, "", "", len(listOfInstances), 0 , "")
            
    if ok == False:
        print("Wrong arguments, use -e 'filename' param to specify environment file, use -s for status Completed,Terminated,Failed, dateFrom and dateTo using format AAAA-MM-DDThh:mm:ssZ, -o to save rusults to file")

def main(argv):
    """Entry point of the script: set the log level to INFO and export the process instances data.

    Args:
        argv (list): The command line arguments (without the script name), see exportProcessInstancesData().
    Returns:
        None
    Raises:
        Exception: any exception raised by exportProcessInstancesData(), for example TypeError, OSError, KeyError, ValueError or requests.exceptions.RequestException.
    """
    logger = logging.getLogger('root')
    logger.setLevel(logging.INFO)    
    exportProcessInstancesData(argv)

if __name__ == "__main__":
    main(sys.argv[1:])
