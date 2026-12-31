"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

import sys, getopt


class CommandLineParamsManager:
    """Parse command line options with getopt and give access to their values.

    Attributes:
        arguments (dict): Parsed options; keys are option names without dashes, values are their string arguments. The special key '__exit__' with value 'true' marks a parsing error.
    """
    
    def __init__(self):
        """Create the manager with an empty arguments dictionary.

        Args:
            None
        Returns:
            None
        Raises:
            None. (only initializes an empty dictionary)
        """
        self.arguments = {}
    

    def builDictionary(self, argv, options, extendedOptions):
        """Parse the command line and store the recognized options in the arguments dictionary.

        Each recognized option is stored without leading dashes as key, with its argument as value. A getopt.GetoptError (unknown option, missing argument) is handled: the '__exit__' key is set to 'true' so that isExit() returns True.

        Args:
            argv (list[str]): Command line arguments, without the program name (e.g. sys.argv[1:]).
            options (str): Short options definition in getopt format (e.g. 'e:').
            extendedOptions (list[str]): Long options definition in getopt format (e.g. ['environment=']).
        Returns:
            None
        Raises:
            TypeError: if argv, options or extendedOptions have an invalid type (e.g. not iterable).
        """
        try:
            opts, args = getopt.getopt(argv, options, extendedOptions)
            for opt, arg in opts:
                opt = opt.replace("-", "")
                if opt in options or opt+"=" in extendedOptions:
                    self.arguments[opt] = arg
        except getopt.GetoptError:
            self.arguments["__exit__"] = "true"

    def isExit(self):
        """Tell whether command line parsing failed and the program should exit.

        Args:
            None
        Returns:
            bool: True if builDictionary() hit a getopt.GetoptError and set the '__exit__' marker, False otherwise.
        Raises:
            None. (only a dictionary lookup with get())
        """
        return self.arguments.get("__exit__") == "true"
    
    def getParam(self, opt, extOpt):
        """Return the value of a parsed command line option.

        The short option name has precedence: the long option name is used only when opt is None.

        Args:
            opt (str): Short option name without the dash (e.g. 'e'); None to skip it.
            extOpt (str): Long option name without dashes and without '=' (e.g. 'environment'); None to skip it.
        Returns:
            str: The argument value of the requested option, or None if both names are None or the option was not given.
        Raises:
            None. (dictionary lookups use get() and never raise KeyError)
        """
        if opt != None:
            return self.arguments.get(opt)
        if extOpt != None:
            return self.arguments.get(extOpt)
        return None
    
    def dumpArguments(self):
        """Print the parsed arguments dictionary to standard output.

        Args:
            None
        Returns:
            None
        Raises:
            None. (printing the dictionary does not raise in normal conditions)
        """
        print(self.arguments)


#---------------------------------------
def test(argv):
    """Command line self-test: parse the '-e/--environment' option and print the values found.

    Prints the parsed arguments and the environment file path read through both the short and the long option name. Terminates the process if the command line is invalid.

    Args:
        argv (list[str]): Command line arguments, without the program name (e.g. sys.argv[1:]).
    Returns:
        None
    Raises:
        SystemExit: if the command line cannot be parsed (unknown option or missing option argument).
        TypeError: if argv is not a sequence of strings.
    """
    envFullPath = None

    cmdLineParamsMgr = CommandLineParamsManager()

    cmdLineParamsMgr.builDictionary(argv, "e:", ["environment="])

    cmdLineParamsMgr.dumpArguments()

    if cmdLineParamsMgr.isExit():
        sys.exit()

    envFullPath = cmdLineParamsMgr.getParam("e", None)
    print('Env opt file is ', envFullPath)
    envFullPath = cmdLineParamsMgr.getParam(None, "environment")
    print('Env extOpt file is ', envFullPath)

if __name__ == "__main__":
    test(sys.argv[1:])
