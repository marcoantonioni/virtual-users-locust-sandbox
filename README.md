# BAW Virtual Users Tool (BAWVUT)

**[WORK IN PROGRESS...]**

<img src="./docs/images/agent2.jpg" width="350" height="350">

Last update: 2027-01-02

> **About this document.** This is an expanded version of [`README.md`](./README.md). Every section now has a **Related code** block that points to the Python classes and methods that implement the topic. The explanations also use the comments and docstrings found in the source.
> Statements about IBM Business Automation Workflow (BAW) behaviour (REST endpoints, task actions, federation) come from the tool's source code and comments. No IBM BAW documentation library was available when this text was written, so check the details against the [IBM BAW documentation](https://www.ibm.com/docs/en/baw/26.0.x) for your release.

## Table of contents
- [Brief introduction](#brief-introduction)
- [License](#license)
- [How to evaluate this tool](#how-to-evaluate-this-tool)
- [Companion repositories](#companion-repositories)
- [Program structure](#program-structure)
- [Configuration files](#configuration-files)
- [Docker image](#docker-image)
- [Description of demo applications](#description-of-demo-applications)
- [Configuration for test scenarios](#configuration-for-test-scenarios)
- [Unit test, query SQLite](#unit-test-query-sqlite)
- [Interactive run (headless=false)](#interactive-run-headlessfalse)
- [K8S run configuration](#k8s-run-configuration)
- [Limitations and known behaviours](#limitations-and-known-behaviours)
- [Development environment setup](#development-environment-setup-and-configuration-linux-env)
- [Run examples](#run-examples)
- [Appendix: notes](#appendix-notes)

---

## Brief introduction

BAWVUT is a tool written in Python that simulates the interaction between users and the **human tasks** of applications deployed in IBM Business Automation Workflow. It works with both Traditional (WAS) and CP4BA (containerized) deployments.

It is built on the open source load testing framework [Locust](https://locust.io) ([documentation](https://docs.locust.io/en/stable/)). Each simulated BAW user is a Locust `FastHttpUser` and its behaviour is a Locust `SequentialTaskSet`. Locust supplies the following:
- spawning and ramp-up of the virtual users (`users`, `spawn-rate`, `run-time`)
- the statistics and the optional web UI
- the event hooks used for the initialization and the unit-test export

BAWVUT supplies the BAW-specific parts: login, task list, claim, release, data update, complete and process creation.

### What a virtual user can do

The tool talks only to BAW human tasks, through the REST APIs that BAW exposes.

| Capability | Action name (`BAW_VU_ACTIONS`) | Implemented by |
|---|---|---|
| Log in | `LOGIN` (always enabled) | [`bawLogin`](./bawsys/bawTasks.py:516) |
| Read the task list for the user | `TASK_LIST` | [`bawRefreshListTask`](./bawsys/bawTasks.py:555) |
| Claim an unassigned (available) task | `CLAIM` | [`bawClaimTask`](./bawsys/bawTasks.py:582) |
| Read the data of a claimed task | `GETDATA` | [`bawGetTaskData`](./bawsys/bawTasks.py:660) |
| Update the data of a task without completing it | `SETDATA` | [`bawSetTaskData`](./bawsys/bawTasks.py:692) |
| Complete a task | `COMPLETE` | [`bawCompleteTask`](./bawsys/bawTasks.py:620) |
| Release a claimed task back to the team | `RELEASE` | [`bawReleaseTask`](./bawsys/bawTasks.py:735) |
| Create a new process instance with an optional start payload | `CREATEPROCESS` | [`bawCreateInstance`](./bawsys/bawTasks.py:772) |

Other characteristics:
- A set of virtual users can be defined for each role of the process (Team Bindings). One virtual user can belong to several roles. Each virtual user has its own password.
- Supported BAW deployments:
  - Traditional (WAS)
  - Containerized (CP4BA)
  - Federated (CP4BA, a mix of BAW and Workflow Process Service, reached through Process Federation Server)
- It can be used as a load generator for **partial** tests of applications and of the underlying infrastructure. It is partial because the browser-side traffic (CSHS and Ajax calls) is not generated. Only the REST calls are, so the server is stressed less than in a real scenario.
- Applications that use IME (Integrated Mobile Experience) cannot be completed autonomously by the tool.
- The tool comes with a sample application and a set of configurations that can be used as examples.
- The tool can be run from the command line or as a container image. With the container image the configuration files must first be placed in a ConfigMap.

**Related code**

| Topic | Code |
|---|---|
| Virtual user class | [`IBMBusinessAutomationWorkflowUser`](./BAWVirtualUsersTool.py:54) |
| Task behaviour | [`SequenceOfBpmTasks`](./bawsys/bawTasks.py:25) |
| BAW REST access, login, team bindings, federation | [`bawsys/bawSystem.py`](./bawsys/bawSystem.py) |

### How a run works

```mermaid
flowchart TD
    A["locust --config=file.conf"] --> B["init_command_line_parser<br/>registers --BAW_ENV, --BAW_USERS,<br/>--BAW_TASK_SUBJECTS, --BAW_USER_TASK_SUBJECTS"]
    B --> C["on_locust_init<br/>load .properties, credentials, subjects,<br/>exposed processes, payload manager"]
    C --> D["Locust spawns N virtual users<br/>IBMBusinessAutomationWorkflowUser"]
    D --> E["__init__: picks the TaskSet and takes<br/>the next credentials from CredentialsManager"]
    E --> F["on_start: reads BAW_BASE_HOST and<br/>think time min/max, selects the actions"]
    F --> G["TaskSet loop<br/>login, create, task list, claim,<br/>getData, setData, complete, release"]
    G --> G
```

---

## License

The tool is open source.

```
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
```


For an introduction to the benefits of end-to-end test automation for business processes see 
[BAWVirtualUsersTool](https://github.com/marcoantonioni/BAWVirtualUsersTool)


The source code of BAWVirtualUsersTool has been documented using **[IBM Bob](https://bob.ibm.com/)**.


---

## How to evaluate this tool

- It is open source, released under the MIT license (https://opensource.org/license/mit/).
- It is non-invasive. Nothing has to be installed on the BAW servers. It works from the outside, simulating the end user for the runtime and the system administrator for the virtual-user configuration.
- It is based on Python 3, which is available on every commonly used operating system.
- It is also offered as a container image, which simplifies the client-side setup.
- It was designed to support IBM customers and IBM partners who cannot use other tools for various reasons.
- The git repositories contain demo applications and pre-configurations that can be used to evaluate the tool with minimal effort.
- The demo applications are available for both the Traditional environment (WAS-ND) and the containerized environment (CP4BA).
- Besides the main test/load tool there is a set of support scripts that simplify the setup and the cleaning of the environment (see [Run examples](#run-examples)).
- For the CP4BA scenario, helpers exist to deploy an LDAP server dedicated to the virtual users and to configure the IDP automatically (see [`generateLDIFForVirtualUsers.py`](./generateLDIFForVirtualUsers.py) and [`iamOnboardUsers.py`](./iamOnboardUsers.py)).
- The tool does not mock any of the services that the tested processes integrate with.

**Related code**

| Statement | Code |
|---|---|
| "simulates the system administrator" | [`GroupsTeamsManager`](./manageGroupsAndTeams.py:22), [`loginPowerUser`](./bawsys/bawSystem.py:1108) |
| "cleaning of the environment" | [`BpmProcessBulkOpsManager`](./bawsys/bawBulkProcessOperations.py:23) |

---

## Companion repositories

This repository is accompanied by two other repositories:
- `virtual-users-locust-apps` contains the BAW applications.
- `virtual-users-locust-test-configs` contains the configurations used for the test runs.

Clone all three repositories so that the file system looks like this:

<pre>
.
├── virtual-users-locust-sandbox
├── virtual-users-locust-apps
└── virtual-users-locust-test-configs
</pre>

The examples in this document refer to the configurations as `../virtual-users-locust-test-configs/configurations/...`.
A smaller set of sample configurations is also kept inside this repository, in [`k8s/conf1`](./k8s/conf1) and [`k8s/conf2`](./k8s/conf2).

---

## Program structure

This section describes the most important Python files. The scripts in the repository root are the entry points. The library modules are in [`bawsys/`](./bawsys).

```mermaid
flowchart LR
    subgraph Root
      M["BAWVirtualUsersTool.py<br/>Locust entry point"]
      CLI["CLI scripts<br/>createProcessInstance, list..., export...,<br/>terminate..., delete..., generate..., iam..., manage..."]
    end
    subgraph bawsys
      T["bawTasks.py<br/>SequenceOfBpmTasks, UnitTestScenario"]
      S["bawSystem.py<br/>REST, login, teams, federation"]
      E["bawEnvironment.py<br/>.properties"]
      C["bawCredentialsManager.py"]
      U["bawUserTaskSubjects.py"]
      P["bawProcessInstanceManager.py<br/>bawExposedProcessManager.py"]
      X["bawUniTestScenario*.py<br/>manager, SQLite, asserter"]
    end
    M --> T
    M --> E
    M --> C
    M --> U
    M --> X
    T --> S
    T --> P
    CLI --> S
    CLI --> E
```

### file: `BAWVirtualUsersTool.py`

This is the main module. It is the file named by the `locustfile` key of the `.conf` file passed to Locust:

```
locust --config=your-config-file
```

It defines a set of Locust event handlers and the class [`IBMBusinessAutomationWorkflowUser`](./BAWVirtualUsersTool.py:54), which holds the data and the operations of one virtual user.

| Element | What it does |
|---|---|
| [`IBMBusinessAutomationWorkflowUser.__init__`](./BAWVirtualUsersTool.py:107) | Selects the TaskSet: [`SequenceOfBpmTasks`](./bawsys/bawTasks.py:25) when `BAW_RUN_MODE` is empty or `load_test`, otherwise [`UnitTestScenario`](./bawsys/bawTasks.py:826). It also takes the next credentials from `CredentialsManager`. When the pool is exhausted it quits the runner. |
| [`configureVirtualUserActions`](./BAWVirtualUsersTool.py:276) | Reads `BAW_VU_ACTIONS`. `LOGIN` is always on. The other valid values are `TASK_LIST`, `CLAIM`, `COMPLETE`, `RELEASE`, `GETDATA`, `SETDATA`, `CREATEPROCESS`. |
| [`setIdleMode`](./BAWVirtualUsersTool.py:303) | Reads the idle notification settings (`BAW_VU_IDLE_NOTIFY`, `BAW_VU_IDLE_NOTIFY_AFTER_NUM_INTERACTIONS`). Notification is on when the first is `true` (case insensitive). An invalid number quits the runner. |
| [`isSubjectForUser`](./BAWVirtualUsersTool.py:230) | Tells whether a task subject is assigned to this user (see [Known behaviours](#limitations-and-known-behaviours)). |
| [`on_start`](./BAWVirtualUsersTool.py:331) | Reads `BAW_BASE_HOST`. It **requires** both `BAW_VU_THINK_TIME_MIN` and `BAW_VU_THINK_TIME_MAX` (integers, seconds). |
| `init_command_line_parser` listener ([line 381](./BAWVirtualUsersTool.py:381)) | Registers the custom arguments `--BAW_ENV`, `--BAW_USERS`, `--BAW_TASK_SUBJECTS`, `--BAW_USER_TASK_SUBJECTS`. |
| [`on_locust_init`](./BAWVirtualUsersTool.py:435) | Global initialization, described below. |
| [`unitTestInstancesExporter`](./BAWVirtualUsersTool.py:552) | Greenlet that exports the data of a unit-test run (see [Unit test](#unit-test-query-sqlite)). |

**Custom command line arguments.** The four `BAW_*` arguments are registered with `include_in_web_ui=True` and can also be given as `LOCUST_BAW_*` environment variables. Because Locust reads its `.conf` file with the same key names, they can be written directly in the `.conf`. This is how the sample [`baw-vu-cfg-1.conf`](./k8s/conf1/baw-vu-cfg-1.conf) works.

**`host` is not used.** The `host` key in the `.conf` is only a placeholder required by Locust. The tool builds every request as an absolute URL from `BAW_BASE_HOST` (and `BAW_IAM_HOST` for CP4BA), so the value is ignored.

**The dynamic payload manager.** `on_locust_init` imports the Python file named by `BAW_PAYLOAD_MANAGER` in the `.properties` file. The `.properties` file is the one referenced by `BAW_ENV` in the `.conf`. The imported module is stored in the variable **`bpmDynamicModule`** (loaded by [`import_module`](./bawsys/bawUtils.py:155)). It supplies the payloads that are generated during a run:
- the data sent when a task is updated or completed
- the start payload for new process instances

Steps performed by `on_locust_init`:
1. Load the `.properties` environment ([`BpmEnvironment`](./bawsys/bawEnvironment.py:19)).
2. Load the credentials ([`CredentialsManager.setupCredentials`](./bawsys/bawCredentialsManager.py:106)).
3. Build the user/task-subject dictionary ([`createUserSubjectsDictionary`](./bawsys/bawUserTaskSubjects.py:81)).
4. Read the exposed (startable) processes and the existing instances (`LoadProcessInstancesInfos`).
5. Import the payload manager into `bpmDynamicModule`.
6. Set the maximum number of instances (`BAW_PROCESS_INSTANCES_MAX`).
7. Spawn the `unitTestInstancesExporter` greenlet. Workers do not spawn it.

If no exposed process is found and a unit-test run was requested, the runner quits immediately.

### file: `bawsys/bawTasks.py`

> The original README placed this file in the root. It is in [`bawsys/`](./bawsys).

It defines two classes:

- [`SequenceOfBpmTasks(SequentialTaskSet)`](./bawsys/bawTasks.py:25) extends Locust's `SequentialTaskSet`. It contains the state and the methods for the basic human-task functions. In a `SequentialTaskSet` the `@task` methods run **in the order of the `tasks` list** (see [line 817](./bawsys/bawTasks.py:817)), one after the other, and then the cycle repeats.
- [`UnitTestScenario(SequenceOfBpmTasks)`](./bawsys/bawTasks.py:826) extends it with [`bawCreateScenarioInstances`](./bawsys/bawTasks.py:858). That method creates and catalogs the process instances that are the object of a unit test. The instances are exported to the SQLite database at the end of the run.

**Order of the `tasks` list.** login, createInstance, refreshList, claim, getData, setData, complete, release. Each entry is gated by `isActionEnabled`, so a disabled action is skipped.

**Helpers** (not `@task` methods):

| Helper | Purpose |
|---|---|
| [`forceLogin`](./bawsys/bawTasks.py:53) | Repeats the login after a 401 response. |
| [`_buildTaskList`](./bawsys/bawTasks.py:203) | Filters the tasks returned by BAW (see below). |
| [`_listTasks`](./bawsys/bawTasks.py:259) | Requests the task list. |
| [`_taskRequest`](./bawsys/bawTasks.py:323) | Common REST call for the task actions. |
| [`_taskClaim`](./bawsys/bawTasks.py:374), [`_taskRelease`](./bawsys/bawTasks.py:389), [`_taskComplete`](./bawsys/bawTasks.py:404) | Task state transitions. |
| [`_taskGetDetails`](./bawsys/bawTasks.py:421), [`_taskGetData`](./bawsys/bawTasks.py:450), [`_taskSetData`](./bawsys/bawTasks.py:481) | Task details and data. |

**Task-to-REST mapping.**

| Virtual user action | BAW REST call (relative to the task URL) |
|---|---|
| Task list | `GET .../rest/bpm/wle/v1/tasks?interaction=claimed_and_available&size=25&processAppName=...` |
| Task details | `GET .../task/<id>?parts=data,actions` |
| Claim | `PUT .../task/<id>?action=assign&toMe=true&parts=none` |
| Release | `PUT .../task/<id>?action=assign&back=true` |
| Get data | `GET .../task/<id>?action=getData&fields=...` |
| Set data | `PUT .../task/<id>?action=setData&params=<urlencoded JSON>` |
| Complete | `PUT .../task/<id>?action=complete&parts=none&params=<urlencoded JSON>` |
| Create instance | `POST` to the process start URL with `parts=header&params=<urlencoded JSON>` |

Details that are useful to know:
- **Interaction filter.** The task-list request always asks for `claimed_and_available`. The `interaction` argument of the tool then filters **locally**. "Available" tasks are those that still have a role. "Claimed" tasks are those that no longer have one.
- **Federated deployment.** With `BAW_DEPLOYMENT_MODE=PAK_FEDERATED` the list comes from `/pfs/rest/bpm/federated/v1/tasks` (Process Federation Server). Each task URL is then rebuilt from the federated system's `restUrlPrefix` followed by `/v1/task/<id>`. In the other modes the URL is `<host><BAW_BASE_URI_SERVER>/rest/bpm/wle/v1/tasks`.
- **Required task actions.** Before acting on a task the code checks that the task's `actions` include `ACTION_CLAIM`, `ACTION_COMPLETE`, `ACTION_SETTASK` and `ACTION_CANCELCLAIM`.
- **HTTP status handling.** [`RestResponseManager`](./bawsys/bawRestResponseManager.py) marks 401 and 409 as success in the Locust statistics. A 401 additionally triggers `forceLogin`. The result is that expected concurrency conflicts (for example, two users claiming the same task) do not appear as failures.
- **Task filtering** in `_buildTaskList` is a pipeline. A task is kept only if all of the following hold:
  1. it belongs to the configured snapshot or tip;
  2. it is in the requested state (claimed or available);
  3. its process name contains one of the values of `BAW_PROCESS_NAMES` (substring match);
  4. [`isSubjectForUser`](./BAWVirtualUsersTool.py:230) accepts its subject.
- **Think time.** `_think()` sleeps `random.randint(min, max)` seconds, using `BAW_VU_THINK_TIME_MIN/MAX`. If the payload manager returns its own `thinkTime` for the task, that value wins. A value of `-1` means "use the global value" ([`_extractPayloadOptionalThinkTime`](./bawsys/bawUtils.py:67)).
- **Instance creation in a load test.** [`pim.consumeInstance()`](./bawsys/bawProcessInstanceManager.py:366) is a shared counter that enforces `BAW_PROCESS_INSTANCES_MAX`. The tool picks a random exposed process ([`nextRandomProcessInfos`](./bawsys/bawExposedProcessManager.py:202)) and checks, with [`loadExposedItemsForUser`](./bawsys/bawExposedProcessManager.py:364), whether the current user may start it. The answer is cached per user and process. The start payload is requested from the payload manager with the subject `"Start-<ProcessName>"`. Only users in the "starter" team can therefore create instances, which is why the number of instances depends on the size of that team.
- **Unit-test creation.** `UnitTestScenario` creates instances **once per class** (class flag `instanceCreated`), with the power user. It creates `BAW_PROCESS_INSTANCES_MAX` instances, then calls `consumeAllInstances`. From that point `bawCreateInstance` does nothing (`isUnitTest=True`). The created PIDs are registered in `TestScenarioManager`. If `CREATEPROCESS` is not in `BAW_VU_ACTIONS`, no instance is created.

For a line-by-line description of the modules see [BAWVUT Main modules descriptions](./docs/BAWVUT-Modules-descriptions.md).

### Authentication ([`bawsys/bawSystem.py`](./bawsys/bawSystem.py))

| Deployment | Method | Flow |
|---|---|---|
| Traditional | [`_loginTraditional`](./bawsys/bawSystem.py:1084) | `GET /rest/bpm/wle/v1/user/current` with HTTP Basic authentication. The cookies returned are reused for the following calls. |
| CP4BA (Zen / IAM) | [`_loginZen`](./bawsys/bawSystem.py:1044) | 1) `POST <BAW_IAM_HOST>/idprovider/v1/auth/identitytoken` (password grant). 2) `GET <BAW_BASE_HOST>/v1/preauth/validateAuth`. 3) The `accessToken` is then sent as a Bearer token. |
| Admin (CLI tools) | [`loginPowerUser`](./bawsys/bawSystem.py:1108) | Logs in with the power user defined in the `.properties` file. |
| Team bindings | [`_csrfToken`](./bawsys/bawSystem.py:887) | `POST /ops/system/login` to obtain the `BPMCSRFToken` needed to change Team bindings. |

[`_isBawTraditional`](./bawsys/bawSystem.py:1024) decides the flow. It depends **only** on `BAW_DEPLOYMENT_MODE == TRADITIONAL`.

User ranges such as `vuxuser1..vuxuser50` are expanded by [`expandUserNames`](./bawsys/bawSystem.py:1006), [`usersRange`](./bawsys/bawSystem.py:974) and [`getUserNumber`](./bawsys/bawSystem.py:948). An invalid range ends the program (`sys.exit`).

---

## Configuration files

Full reference: [BAWVUT-Configuration](./docs/BAWVUT-Configuration.md)

A run is described by these files:

| File | Referenced by | Purpose | Loaded by |
|---|---|---|---|
| `*.conf` | `locust --config` | Locust options and the four `BAW_*` arguments | Locust |
| `*.properties` | `BAW_ENV` | BAW connection, run mode, actions, think time, limits, unit-test settings, payload and assert manager | [`BpmEnvironment`](./bawsys/bawEnvironment.py:19) |
| Users CSV | `BAW_USERS` | Virtual-user credentials | [`CredentialsManager`](./bawsys/bawCredentialsManager.py:84) |
| Task subjects CSV | `BAW_TASK_SUBJECTS` | Subject id → subject text | [`setupTaskSubjects`](./bawsys/bawUserTaskSubjects.py:18) |
| User task subjects CSV | `BAW_USER_TASK_SUBJECTS` | User → subject ids | [`setupUserTaskSubjects`](./bawsys/bawUserTaskSubjects.py:45) |
| Payload manager `.py` | `BAW_PAYLOAD_MANAGER` | Builds the payloads | [`import_module`](./bawsys/bawUtils.py:155) |
| Assert manager `.py` | `BAW_UNIT_TEST_ASSERTS_MANAGER` | Unit-test assertions | [`ScenarioAssertsManager`](./bawsys/bawUniTestScenarioAssertManager.py) |

### `.conf` file

Sample from [`k8s/conf1/baw-vu-cfg-1.conf`](./k8s/conf1/baw-vu-cfg-1.conf). The keys are:
`locustfile`, `headless`, `host`, `only-summary`, `users`, `spawn-rate`, `run-time`, `loglevel`, `BAW_ENV`, `BAW_USERS`, `BAW_TASK_SUBJECTS`, `BAW_USER_TASK_SUBJECTS`.
- `users`, `spawn-rate` and `run-time` are plain Locust options. Locust stops the run at `run-time`.
- `headless = false` opens the Locust web UI (see [Interactive run](#interactive-run-headlessfalse)).

### `.properties` file

[`BpmEnvironment`](./bawsys/bawEnvironment.py:19) parses the file with `jproperties` ([`loadEnvironment`](./bawsys/bawEnvironment.py:110)). It strips surrounding quotes from values. [`getValue`](./bawsys/bawEnvironment.py:135) reads a key. `dumpValues` prints the environment and **masks any key containing `PASSWORD`**.

> **Security.** Passwords are stored in clear text in the `.properties` and CSV files. TLS certificate verification is disabled in every `requests` call (`verify=False`). Use the tool only against test environments, and do not commit real credentials.

### Users CSV (`BAW_USERS`)

[`CredentialsManager.setupCredentials`](./bawsys/bawCredentialsManager.py:106) reads a CSV with columns **`NAME,PASSWORD,EMAIL`**. (The older `BAWVUT-Configuration.md` calls them "user-id, password, email".)
- `NAME` may be a range, such as `vuxuser1..vuxuser50`.
- Lines that start with `#` are comments. Rows without a password are skipped.
- The order in which users are handed out ([`getNextUserCredentials`](./bawsys/bawCredentialsManager.py:162)) depends on the configured mode: `SORTED_FIFO` (file order), `LIFO` (reversed) or `RANDOM` (shuffled).
- Users are popped from the right-hand end of the list.
  - With the **TWINS** strategy the credential is put back at the left-hand end, so the same user can be reused by several virtual users.
  - With **UNIQUE**, when the pool is exhausted the run quits.

### Task subjects

A *subject* is a short text used to recognise a task and to choose the payload for it.
- Subjects file (`TASK_SUBJECTS,SUBJECT_TEXT`): [`setupTaskSubjects`](./bawsys/bawUserTaskSubjects.py:18). Example from [`TS-TEST1.csv`](./k8s/conf1/TS-TEST1.csv): `TS1` = "Compile Data [CCTR]", `TS3` = "Compile Request [CCA]".
- User ↔ subjects file (`USER,TSN1..n`): [`setupUserTaskSubjects`](./bawsys/bawUserTaskSubjects.py:45). Example from [`US-TS-TEST1.csv`](./k8s/conf1/US-TS-TEST1.csv): `vuxuser1..vuxuser49` handle `TS1,TS3`, `vuxuser50..vuxuser100` handle `TS2,TS4`.
- The two files are merged by [`createUserSubjectsDictionary`](./bawsys/bawUserTaskSubjects.py:81) into [`BpmUserSubjects`](./bawsys/bawUserTaskSubjects.py:105) objects, one per user.

### Payload manager contract

The template is [`bawsys/TEMPLATE_PAYLOAD_MANAGER.yp`](./bawsys/TEMPLATE_PAYLOAD_MANAGER.yp). A payload manager must implement:

```python
def isMatchingTaskSubject(taskSubjectText, subjectFromUserDictionary):
    ...

def buildPayloadForSubject(text, preExistPayload=None, unitTestCreateIndex=None):
    # must return {"jsonObject": {...}, "thinkTime": <seconds or -1>}
    ...
```

- `text` is the subject of the task. For process creation it is `"Start-<ProcessName>"`.
- `preExistPayload` is the current task data when the tool has just read it.
- `unitTestCreateIndex` is passed **only** for the `Start-` payloads of a unit-test run. It lets the manager generate distinct data for each created instance.
- `thinkTime` of `-1` means "use `BAW_VU_THINK_TIME_MIN/MAX`".

### Assert manager contract

[`bawsys/TEMPLATE_ASSERT_MANAGER.yp`](./bawsys/TEMPLATE_ASSERT_MANAGER.yp) defines a single entry point, `executeAsserts(asserter, listOfInstances)` (see [Unit test](#unit-test-query-sqlite)).

### Corrections and gaps in the older configuration document

| Topic | Note |
|---|---|
| `BAW_VU_THINK_TIME_MAX` | **Required** by [`on_start`](./BAWVirtualUsersTool.py:331), but missing from `BAWVUT-Configuration.md`. |
| `TASK_LIST` action | Valid in `BAW_VU_ACTIONS` (`keyBAW_ACTION_REFRESH_TASK_LIST`), but missing from the documented list. |
| `CLAIM` | Means "claim an **un**assigned task", not "an unassign task". |
| `BAW_TASK_LIST_STRATEGY`, `BAW_USERS_TYPE` | Defined, but not used by the code. Only commented-out lines refer to them. |
| `BAW_DEPLOYMENT_MODE` | The key that actually drives the behaviour (`TRADITIONAL`, `PAK_FEDERATED`, …). The sample `env1.properties` sets `BAW_TASK_LIST_STRATEGY=FEDERATEDPORTAL` but no `BAW_DEPLOYMENT_MODE`. |

---

## Docker image

Full reference: [BAWVUT-Docker](./docs/BAWVUT-Docker.md)

The [`Dockerfile`](./Dockerfile):
- Base image: `registry.redhat.io/ubi9/python-312` (UBI 9, Python 3.12).
- Installs `locust`, `jproperties`, `jsonpath-ng`, `sqlite-utils`, `warlock` with `pip`.
- Copies `bawsys/*.py`, `bawsys/*.yp` and the root `*.py` files to `/bawvut`.
- Creates `/bawvut/bawsys`, `/bawvut/configurations` and `/bawvut/outputdata`.
- `EXPOSE 8089` (Locust web UI). The default `CMD` only prints the usage.

Typical use (see the Docker document for the exact build and push commands):
- mount your configuration at `-v <conf>:/bawvut/configurations`
- mount a folder for the results at `-v <out>:/bawvut/outputdata`
- add `-p 8089:8089` for a non-headless run
- **rewrite every path in the `.conf` and `.properties` files to `/bawvut/...`** so that they point inside the container

---

## Description of demo applications

The full catalogue of demo applications is kept in the `virtual-users-locust-apps` repository. This part is still **[TBD]**. The information below comes from what is visible in this repository.

- The sample configurations (`k8s/conf1`, `k8s/conf2`) target the **VirtualUsersSandbox** process application. The task subjects are written for the `[CCTR]` and `[CCA]` roles ("Compile Data", "Validate Data", "Compile Request", "Authorize Request"). Run-example commands refer to the process `VUSClaimCompleteTwoRoles`.
- A demo application normally comes with a set of matching files:
  - process application acronym and snapshot, in the `.properties` file
  - Team Bindings, in the groups and teams CSV files
  - task subject files
  - a payload manager and an assert manager, which can be generated with [`generateCodeFromTemplates.py`](#data-model-and-code-template-generation)

---

## Configuration for test scenarios

There are two run modes, selected by `BAW_RUN_MODE`:

| `BAW_RUN_MODE` | TaskSet | Goal |
|---|---|---|
| empty or `load_test` | [`SequenceOfBpmTasks`](./bawsys/bawTasks.py:25) | Generate load for the duration of the run. |
| anything else (unit test) | [`UnitTestScenario`](./bawsys/bawTasks.py:826) | Create a known set of instances, drive them to the end and check the result. |

Main keys:

| Key | Meaning |
|---|---|
| `BAW_VU_ACTIONS` | Actions the users may perform (`TASK_LIST`, `CLAIM`, `COMPLETE`, `RELEASE`, `GETDATA`, `SETDATA`, `CREATEPROCESS`). `LOGIN` is implicit. |
| `BAW_VU_THINK_TIME_MIN`, `BAW_VU_THINK_TIME_MAX` | Think time range in seconds. Both are required. |
| `BAW_PROCESS_NAMES` | Process names to work on (substring match). |
| `BAW_PROCESS_INSTANCES_MAX` | Maximum number of instances that are started. |
| `BAW_UNIT_TEST_MAX_DURATION` | Unit-test time limit in **minutes**. If unset, the time check is skipped. |
| `BAW_DEPLOYMENT_MODE` | `TRADITIONAL`, or a CP4BA mode (`PAK_FEDERATED` uses the federated task list). |
| `BAW_BASE_HOST`, `BAW_BASE_URI_SERVER`, `BAW_IAM_HOST` | Where to connect. |

> Enabling `RELEASE` together with `COMPLETE` lets users release already claimed tasks at random, so fewer tasks will complete.

### a) Traditional scenario (WAS)

- `BAW_DEPLOYMENT_MODE=TRADITIONAL`.
- Authentication is HTTP Basic against `/rest/bpm/wle/v1/user/current` ([`_loginTraditional`](./bawsys/bawSystem.py:1084)).
- Requests go to `<BAW_BASE_HOST><BAW_BASE_URI_SERVER>/rest/bpm/wle/v1/...`.
- There is no IAM. Users and groups come from the WAS user registry. The Team Bindings are managed in the Process Admin Console, or with [`manageGroupsAndTeams.py`](./manageGroupsAndTeams.py).

### b) Containerized scenario (CP4BA)

- Any value of `BAW_DEPLOYMENT_MODE` other than `TRADITIONAL` uses the IAM/Zen login ([`_loginZen`](./bawsys/bawSystem.py:1044)). `BAW_IAM_HOST` must be set.
- Virtual users normally live in an LDAP server dedicated to them. Generate the LDIF and credential files with [`generateLDIFForVirtualUsers.py`](./generateLDIFForVirtualUsers.py), then onboard the users into IAM with [`iamOnboardUsers.py`](./iamOnboardUsers.py).
- `BAW_DEPLOYMENT_MODE=PAK_FEDERATED` makes the task list come from Process Federation Server (`/pfs/rest/bpm/federated/v1/tasks`).
- `iamOnboardUsers.py` uses the administrator credentials `BAW_IAM_USER_NAME` and `BAW_IAM_PASSWORD` from the `.properties` file.

### Preparing the users and the teams

The order of a full setup is in [`docs/BAWVUT-UserGuide.md`](./docs/BAWVUT-UserGuide.md):

1. Configure the runtime sandbox.
2. Configure the virtual users (LDIF).
3. Deploy the application.
4. Configure groups and teams.
5. Generate the templates.
6. Customise the payload and assert managers.
7. Update the `.conf` file.
8. Run.

---

## Unit test, query SQLite

A unit test creates a known number of process instances, lets the virtual users drive them, and then exports and checks the results.

```mermaid
flowchart TD
    A["UnitTestScenario.bawCreateScenarioInstances<br/>create BAW_PROCESS_INSTANCES_MAX instances<br/>(power user, once per class)"] --> B["PIDs registered in TestScenarioManager"]
    B --> C["Virtual users claim / set data / complete / release"]
    C --> D["unitTestInstancesExporter greenlet<br/>waits 15s, then polls every 5s"]
    D --> E{"time limit exceeded<br/>or instances Completed/<br/>Terminated/Failed >= max?"}
    E -- no --> D
    E -- yes --> F["stop runner<br/>export instances by PID"]
    F --> G["JSON file<br/>(BAW_UNIT_TEST_OUT_FILE_NAME)"]
    F --> H["SQLite DB (optional)"]
    H --> I["run asserts (optional)<br/>failures in .failures file"]
    I --> J["clear stats and quit"]
```

**Related code**

| Element | Code |
|---|---|
| Scenario end detection | [`TestScenarioManager`](./bawsys/bawUniTestScenarioManager.py:24), [`pollInstances`](./bawsys/bawUniTestScenarioManager.py:85) |
| Export greenlet | [`unitTestInstancesExporter`](./BAWVirtualUsersTool.py:552) |
| JSON output | [`_writeOutScenarioInstances`](./bawsys/bawUtils.py:110) |
| SQLite export | [`TestScenarioSqliteExporter`](./bawsys/bawUniTestScenarioSqliteExport.py:17) |
| Assertions | [`ScenarioAssertsManager.executeAsserts`](./bawsys/bawUniTestScenarioAssertManager.py:43), [`ScenarioAsserter`](./bawsys/bawUniTestScenarioAsserter.py:85) |

**When does a scenario end?** [`pollInstances`](./bawsys/bawUniTestScenarioManager.py:85) ends the scenario when:
- the time limit `BAW_UNIT_TEST_MAX_DURATION` (minutes) is exceeded (skipped when the key is not set), **or**
- at least `BAW_PROCESS_INSTANCES_MAX` instances are in state `Completed`, `Terminated` or `Failed`.

**JSON output.** If `BAW_UNIT_TEST_OUT_FILE_NAME` is empty the JSON is printed to standard output. The structure is:

```json
{
  "startedAt": "...",
  "endedAt": "...",
  "numOfInstances": 10,
  "timeExceeded": false,
  "assertsManager": "...",
  "instances": [
    { "processName": "...", "processId": "...", "state": "...", "variables": { } }
  ]
}
```

The same format is produced by [`exportProcessInstancesData.py`](./exportProcessInstancesData.py).

**SQLite output.** Enabled with `BAW_UNIT_TEST_OUT_USE_DB=true`. The database file is **deleted and re-created on every run**.

| Table | Columns |
|---|---|
| `BAW_PROCESS_INSTANCES` | `PID`, `DATA` (JSON of the instance) |
| `BAW_UNIT_TEST_SCENARIO` | `STARTED_AT`, `ENDED_AT`, `NUM_INSTANCES`, `TIME_LIMIT_EXCEEDED`, `ASSERTS_MGR` |

Queries (they need `sqlite-utils` and, optionally, `jq`):

```bash
# scenario summary
sqlite-utils query --json-cols ../virtual-users-locust-test-configs/outputdata/unittest-scenario1-sqlite.db \
  "SELECT * FROM BAW_UNIT_TEST_SCENARIO" | jq .

# all instances with their data
sqlite-utils query --json-cols ../virtual-users-locust-test-configs/outputdata/unittest-scenario1-sqlite.db \
  "SELECT * FROM BAW_PROCESS_INSTANCES" | jq .

# count of instances by state (DATA is JSON, so use json_extract)
sqlite-utils query ../virtual-users-locust-test-configs/outputdata/unittest-scenario1-sqlite.db \
  "SELECT json_extract(DATA,'$.state') AS state, count(*) AS n FROM BAW_PROCESS_INSTANCES GROUP BY state"
```

(The `json_extract` query assumes each `DATA` value has a top-level `state` field, as in the JSON output above. Inspect one row first.)

### Assertions

Assertions run only when **all** of these hold:
- `BAW_UNIT_TEST_OUT_USE_DB=true`
- `BAW_UNIT_TEST_RUN_ASSERTS_MANAGER=true`
- `BAW_UNIT_TEST_ASSERTS_MANAGER` points to an assert-manager module

Failures are written to `<BAW_UNIT_TEST_OUT_FILE_NAME>.failures`. The file is **removed** if every assertion passes.

The assert manager receives a [`ScenarioAsserter`](./bawsys/bawUniTestScenarioAsserter.py:85) that evaluates JSONPath expressions with `jsonpath-ng` (extended syntax, [`_parseJsonPath`](./bawsys/bawUniTestScenarioAsserter.py:68)). In every assertion, **all** the items selected by the path must satisfy the condition.

| Group | Methods |
|---|---|
| Count | `assertItemsCountEquals`, `assertItemsCountNotEquals` |
| Equality | `assertEqual`, `assertNotEqual` |
| Order | `assertGreaterThan`, `assertGreaterEqualThan`, `assertLesserThan`, `assertLesserEqualThan` |
| Presence | `assertNull` (variable absent), `assertNotNull` |
| Boolean | `assertTrue`, `assertFalse` |

String values must be passed already quoted, as JSONPath needs them (for example `"'Completed'"`).

> Whether a run is treated as a unit test is decided in [`on_locust_init`](./BAWVirtualUsersTool.py:435) by `isUnitTestRun`. That flag actually looks at `BAW_UNIT_TEST_RUN_ASSERTS_MANAGER`, not at `BAW_RUN_MODE`.

---

## Interactive run (headless=false)

With `headless = false` in the `.conf` file (or without `--headless` on the command line), Locust starts its **web UI** on port **8089** and waits for you to start the test.

```
locust --config=../virtual-users-locust-test-configs/configurations/baw-cp4ba/baw-vu-cfg-1.conf
# then open http://localhost:8089
```

In the UI you can:
- choose the number of users and the spawn rate
- start and stop the run, and watch the statistics and charts in real time
- see and edit the custom arguments `BAW_ENV`, `BAW_USERS`, `BAW_TASK_SUBJECTS`, `BAW_USER_TASK_SUBJECTS`. They appear in the UI because [their registration](./BAWVirtualUsersTool.py:381) uses `include_in_web_ui=True`.

Because 401 and 409 responses are recorded as success in the statistics, use the log and the BAW server side to investigate them.

In a container, expose the port with `-p 8089:8089`.

---

## K8S run configuration

Files: [`k8s/deploy-bawvut.sh`](./k8s/deploy-bawvut.sh), [`k8s/passi-deployment.txt`](./k8s/passi-deployment.txt) (the steps, in Italian), and the sample sets [`k8s/conf1`](./k8s/conf1) and [`k8s/conf2`](./k8s/conf2).

**What the script creates.** [`deploy-bawvut.sh`](./k8s/deploy-bawvut.sh) reads these environment variables:
`TNS` (namespace), `BAWVUT_IMAGE`, `BAWVUT_NAME`, `BAWVUT_REPLICAS`, `BAWVUT_OUTPUT_FOLDER`, `BAWVUT_CONFIG_FILE_NAME`.
The Deployment:
- mounts the ConfigMap `bawvut-configurations` at `/bawvut/configurations`
- mounts an `emptyDir` at `/bawvut/outputdata`
- runs `locust --config=/bawvut/configurations/<config file> && sleep infinity`. The `sleep` keeps the pod alive so that you can copy the results out.
- runs as non-root with the capabilities dropped

**Procedure.**
1. Copy your configuration files into `conf1` or `conf2` (one for a LOAD scenario, one for a UNIT scenario).
2. Use `sed` to rewrite the paths to `/bawvut/...`.
3. Create the ConfigMap, for example `oc create cm bawvut-configurations --from-file=<folder>`.
4. Run `deploy-bawvut.sh`.
5. Follow the run with `oc logs -f <pod>`.
6. Copy the results with `oc cp <pod>:/bawvut/outputdata <local folder>`.

**Rules to remember.**
- The ConfigMap mount is **read-only**. Every output path (JSON, SQLite, `.failures`) must point to `/bawvut/outputdata`.
- Each replica is an **independent, standalone** Locust process. Replicas do not share a user pool or the `BAW_PROCESS_INSTANCES_MAX` counter. Give each replica its own user set, or use the TWINS strategy so that they can reuse credentials.
- The note about "intra cluster URLs" in `passi-deployment.txt` is marked *doesn't work*. Use the external route.

---

## Limitations and known behaviours

**Limitations in this version**

1. The tool does not manage the start of optional activities.
2. Applications that use IME cannot be completed by the tool.
3. The task-list page size is hard-coded to **25**. Tasks beyond the first page are not seen.
4. TLS verification is disabled (`verify=False`) on every HTTP call made with `requests`. Timeouts are `HTTP_TIMEOUT=60` s ([`bawUtils`](./bawsys/bawUtils.py)), and 600 s for the read of bulk operations.
5. Because only REST is used, the load is lower than that of real browser sessions.

**Behaviours that you may not expect**

| Behaviour | Explanation |
|---|---|
| Subject filter does not exclude tasks | [`isSubjectForUser`](./BAWVirtualUsersTool.py:230) compares the result of `isMatchingTaskSubject(...)` with `-1` (line 248). The default template returns a boolean, and `False != -1` is true. Any task therefore matches a user that has at least one subject. This was noted as finding V9 in [`optmizations/optimizations-20261230-095322.md`](../../optmizations/optimizations-20261230-095322.md) and left unchanged on purpose. If you rely on the subject filter, make your `isMatchingTaskSubject` return an integer index (or `-1`), or review the comparison. |
| Unused configuration keys | `BAW_TASK_LIST_STRATEGY` and `BAW_USERS_TYPE` have no effect. |
| Bulk operations scope | `terminateProcessBulk.py` and `deleteProcessBulk.py` act on the **whole process application** (`projectFilter=BAW_PROCESS_APPLICATION_ACRONYM`), not only on the processes listed in `BAW_PROCESS_NAMES`. |
| 401 and 409 count as success | See [Program structure](#file-bawsysbawtaskspy). |
| `-t` of `deleteProcessBulk.py` | Only the literal `true` enables the delete phase. |

---

## Development environment setup and configuration (Linux env)

Install the Python modules:

```
pip install locust
pip install jproperties
pip install warlock
pip install jsonpath-ng

# optional
pip install sqlite-utils

# update to the latest version
pip3 install -U --pre locust
```

| Module | Used for |
|---|---|
| `locust` | Load generation framework |
| `jproperties` | Reading `.properties` files ([`BpmEnvironment`](./bawsys/bawEnvironment.py:19)) |
| `jsonpath-ng` | Unit-test assertions ([`ScenarioAsserter`](./bawsys/bawUniTestScenarioAsserter.py:85)) |
| `warlock` | JSON-schema models in the generated `..._JsonSchema.py` files |
| `sqlite-utils` | SQLite export and queries ([`TestScenarioSqliteExporter`](./bawsys/bawUniTestScenarioSqliteExport.py:17)) |

---

## Run examples

How many instances are started?
- In a **LOAD_TEST** scenario, when `CREATEPROCESS` is in `BAW_VU_ACTIONS`, the number of started instances is variable. It depends on the number of users in the Team defined as "starter" and on the actions each user can perform in sequence, according to `BAW_VU_ACTIONS`.
- In a **UNIT_TEST** scenario, the number of *completed* instances depends on the time limit `BAW_UNIT_TEST_MAX_DURATION`.
- In both scenarios the maximum number of started instances is `BAW_PROCESS_INSTANCES_MAX`.

*!!! ===>> Before running any scenario, update the configuration files for your runtime environment.*

All the command line scripts read their options with [`bawCommandLineManager.py`](./bawsys/bawCommandLineManager.py) (`getopt`).

| Script | Options | Purpose |
|---|---|---|
| [`createProcessInstance.py`](./createProcessInstance.py) | `-e` env, `-i` instances | Create instances |
| [`listProcessInstances.py`](./listProcessInstances.py) | `-e -s -f -t` | List instances |
| [`exportProcessInstancesData.py`](./exportProcessInstancesData.py) | `-e -s -f -t -n -o` | Export instance data as JSON |
| [`terminateProcessBulk.py`](./terminateProcessBulk.py) | `-e` | Terminate active instances |
| [`deleteProcessBulk.py`](./deleteProcessBulk.py) | `-e -t true` | Terminate, then delete |
| [`generateCodeFromTemplates.py`](./generateCodeFromTemplates.py) | `-e -o -a -f` | Generate payload, data model, schema and assert manager code |
| [`generateLDIFForVirtualUsers.py`](./generateLDIFForVirtualUsers.py) | `-c -l -u` | LDIF and credentials CSV |
| [`iamOnboardUsers.py`](./iamOnboardUsers.py) | `-e -f -d` | Onboard users in CP4BA IAM |
| [`manageGroupsAndTeams.py`](./manageGroupsAndTeams.py) | `-e -o -g -t` | Add or remove users from groups and teams |

### Run Unit Test or Load Test

The run type is defined by the `BAW_RUN_MODE` variable.

```
locust --config=../virtual-users-locust-test-configs/configurations/baw-cp4ba/baw-vu-cfg-1.conf
```

### Create process instances

Example for 10 instances.

```
python ./createProcessInstance.py -e ../virtual-users-locust-test-configs/configurations/baw-cp4ba/env1.properties -i 10
```

Implemented by [`BpmProcessInstanceManager._createProcessInstancesBatch`](./bawsys/bawProcessInstanceManager.py:648). Each instance is created from a random exposed process. The batch aborts after **5 consecutive failures**, retrying after 1 second each time.

### List process instances

Select process instances using filters for state (`-s`) and time range from-date (`-f`) / to-date (`-t`). The date format is `YYYY-MM-DDThh:mm:ssZ`.

```
python ./listProcessInstances.py -e ../virtual-users-locust-test-configs/configurations/baw-cp4ba/env1.properties -s Active,Terminated,Completed,Failed -f 2025-03-01T00:00:00Z -t 2025-03-31T00:00:00Z
```

Implemented by [`searchProcessInstances`](./bawsys/bawProcessInstanceManager.py:467), which calls `POST /processes/search?projectFilter=<acronym>&statusFilter=...&modifiedAfter=...&modifiedBefore=...`.

### Export process instance data

Export the instances of a specific process template (`-n`), using the filters for state (`-s`) and time range (`-f` / `-t`).

Export to standard output:

```
python ./exportProcessInstancesData.py -e ../virtual-users-locust-test-configs/configurations/baw-cp4ba/env1.properties  -s Active,Terminated,Completed,Failed -f 2025-03-01T00:00:00Z -t 2025-03-31T00:00:00Z -n VUSClaimCompleteTwoRoles
```

Export to file:

```
python ./exportProcessInstancesData.py -e ../virtual-users-locust-test-configs/configurations/baw-cp4ba/env1.properties  -s Active,Terminated,Completed,Failed -f 2025-03-01T00:00:00Z -t 2025-03-31T00:00:00Z -n VUSClaimCompleteTwoRoles -o ../virtual-users-locust-test-configs/outputdata/VUSClaimCompleteTwoRoles-instances.json
```

The JSON has the same structure as the unit-test output (see [Unit test](#unit-test-query-sqlite)).

### Terminate instances

Terminate the running instances. Implemented by [`BpmProcessBulkOpsManager`](./bawsys/bawBulkProcessOperations.py:23), which calls `PUT /process/bulkWithFilters` for the states **Active, Failed and Suspended**.

```
python ./terminateProcessBulk.py -e ../virtual-users-locust-test-configs/configurations/baw-cp4ba/env1.properties
```

> **Scope:** the operation affects **all** the instances of the process application `BAW_PROCESS_APPLICATION_ACRONYM`, not only those of the processes defined in the configuration file (the original README said otherwise).

### Delete instances

Terminate all running instances. If `-t` is set to `true`, the tool then also deletes the instances in state **Completed and Terminated**. (Any other value of `-t` skips the delete.) The same scope note applies.

```
python ./deleteProcessBulk.py -e ../virtual-users-locust-test-configs/configurations/baw-cp4ba/env1.properties -t true
```

### Data model and code template generation

This command exports the data model of the process application and creates Python files that help generate the payloads for the human tasks of the process.

Implemented by [`PayloadTemplateManager`](./bawsys/bawTemplateManager.py:218), [`DataTypeTemplate`](./bawsys/bawTemplateManager.py:20) and [`generateTemplates`](./bawsys/bawTemplateManager.py:401).

Generated files (names use **underscores**, and dots in the snapshot name become `_`):

<pre>
payloadManager_<i>App</i>_<i>Acronym</i>_<i>Snapshot</i>[_tip].py
payloadManager_<i>App</i>_<i>Acronym</i>_<i>Snapshot</i>[_tip]_DataModel.py
payloadManager_<i>App</i>_<i>Acronym</i>_<i>Snapshot</i>[_tip]_JsonSchema.py
assertManager_<i>App</i>_<i>Acronym</i>_<i>Snapshot</i>[_tip].py
</pre>

- `..._DataModel.py` provides `newXxx()` factory functions that build the business objects.
- `..._JsonSchema.py` provides [warlock](https://github.com/bcwaldon/warlock) models generated from the JSON schema.
- The templates are read from `./bawsys/TEMPLATE_*.yp`, so the script **must be run from the repository root**.
- Existing files are **not overwritten** unless `-f` is given.

For more details see `BAWVUT-DataModelAndCodeTemplate` (referenced by the original README, but not present in [`docs/`](./docs) at the time of writing).

*!!! ===>> Before running a generation make a backup of your previously generated files.*

```
python ./generateCodeFromTemplates.py -e ../virtual-users-locust-test-configs/configurations/baw-cp4ba/env1.properties -o ../virtual-users-locust-test-configs/configurations/managers
```

### Generate users and groups in LDIF files and user credentials in CSV files

This command generates an *.ldif* file and a *.csv* file.
- The *.ldif* file contains the users and the groups defined in the *.properties* file.
- The *.csv* file contains the user ids and passwords, in the format `NAME,PASSWORD,EMAIL` (the email is `none@nowhere.net`). It is the file to use as `BAW_USERS`. (The original README called it `.creds`.)

Implemented by [`LdifGenerator`](./generateLDIFForVirtualUsers.py:200). The configuration keys ([`bawLdiffConfiguration.py`](./bawsys/bawLdiffConfiguration.py)) are:

| Key | Meaning |
|---|---|
| `LDIF_DOMAIN_NAME`, `LDIF_DOMAIN_NAME_SUFFIX` | Domain of the directory |
| `LDIF_USER_PREFIX` | Users are named `prefix1..prefixN` |
| `LDIF_USER_PASSWORD` | Password given to every user |
| `LDIF_USERS_TOTAL` | Number of users |
| `LDIF_GROUP_ALL_USER_PREFIX` | The group of all users is named `<prefix>-<domain>` |
| `LDIF_GROUPS` | `[Group:offset:count] \| [Group:offset:count]`: a group of `count` users starting at `offset` |

For more details see `BAWVUT-UsersAndGroupsDefinition` (referenced by the original README, but not present in [`docs/`](./docs) at the time of writing).

```
python generateLDIFForVirtualUsers.py -c ../virtual-users-locust-test-configs/configurations/ldif4vu-cfg1.properties -l ../virtual-users-locust-test-configs/configurations/vux-cfg1.ldif -u ../virtual-users-locust-test-configs/configurations/creds-cfg1.csv
```

### Onboard users into CP4BA IAM

This command onboards the users defined in the `.csv` file into the CP4BA deployment. Run it after the deployment and configuration of the LDAP server for the *.ldif* domain and after the IDP configuration that points to that LDAP. For the CP4BA IDP configuration see the git repository [cp4ba-idp-ldap](https://github.com/marcoantonioni/cp4ba-idp-ldap).

Flow:
1. Obtain an IAM token with `BAW_IAM_USER_NAME` / `BAW_IAM_PASSWORD`.
2. Obtain a Zen token.
3. `POST /usermgmt/v1/user/bulk` with the users as `external` users, role `zen_user_role`, and `realm_name` set from `-d`.

Users without an email address are skipped and logged as an error.

```
python ./iamOnboardUsers.py -e ../virtual-users-locust-test-configs/configurations/baw-cp4ba/env1.properties -d vuxdomain -f ../virtual-users-locust-test-configs/configurations/creds-cfg1.csv
```

### Add / Remove users from BPM Groups (Process Admin Console / Groups management)

Implemented by [`GroupsTeamsManager`](./manageGroupsAndTeams.py:22). The groups CSV has the columns `GROUP,USER`. Each row results in `PUT /group/<name>?action=addMember|removeMember&user=<user>`. Rows that start with `#` are ignored and user ranges are expanded. If `-o` is missing, nothing is done.

Add users to Groups:

```
python ./manageGroupsAndTeams.py -e ../virtual-users-locust-test-configs/configurations/baw-cp4ba/env1.properties -g ../virtual-users-locust-test-configs/configurations/groups-vu-cfg1.csv -o add
```

Remove users from Groups:

```
python ./manageGroupsAndTeams.py -e ../virtual-users-locust-test-configs/configurations/baw-cp4ba/env1.properties -g ../virtual-users-locust-test-configs/configurations/groups-vu-cfg1.csv -o remove
```

### Add / Remove users from Teams (Process Admin Console / Installed Apps / Application Details)

The teams CSV has the columns `TEAM,GROUP,USER,MANAGER`. The tool changes the Team Bindings through `/ops/std/bpm/containers/<acronym>/versions/<snapshot>/team_bindings`, sending the `BPMCSRFToken` header obtained by [`_csrfToken`](./bawsys/bawSystem.py:887).

> Team Bindings can only be changed on a **non-tip snapshot**. That is why the examples use `env1-0.3.11.properties` (a properties file that points to a named snapshot) instead of `env1.properties`.

Add users to Teams:

```
python ./manageGroupsAndTeams.py -e ../virtual-users-locust-test-configs/configurations/baw-cp4ba/env1-0.3.11.properties -t ../virtual-users-locust-test-configs/configurations/teams-vu-cfg1.csv -o add
```

Remove users from Teams:

```
python ./manageGroupsAndTeams.py -e ../virtual-users-locust-test-configs/configurations/baw-cp4ba/env1-0.3.11.properties -t ../virtual-users-locust-test-configs/configurations/teams-vu-cfg1.csv -o remove
```

Add users and groups to Teams:

```
python ./manageGroupsAndTeams.py -e ../virtual-users-locust-test-configs/configurations/baw-cp4ba/env1-0.3.11.properties -g ../virtual-users-locust-test-configs/configurations/groups-vu-cfg1.csv -t ../virtual-users-locust-test-configs/configurations/teams-vu-cfg1.csv -o add
```

Remove users and groups from Teams:

```
python ./manageGroupsAndTeams.py -e ../virtual-users-locust-test-configs/configurations/baw-cp4ba/env1-0.3.11.properties -g ../virtual-users-locust-test-configs/configurations/groups-vu-cfg1.csv -t ../virtual-users-locust-test-configs/configurations/teams-vu-cfg1.csv -o remove
```

### Unit Test data, query against exported SQLite db

```
sqlite-utils query --json-cols ../virtual-users-locust-test-configs/outputdata/unittest-scenario1-sqlite.db "SELECT * FROM BAW_UNIT_TEST_SCENARIO" | jq .
sqlite-utils query --json-cols ../virtual-users-locust-test-configs/outputdata/unittest-scenario1-sqlite.db "SELECT * FROM BAW_PROCESS_INSTANCES" | jq .
```

See [Unit test, query SQLite](#unit-test-query-sqlite) for the table layout.

Note: this tool is in no way intended to replace the use of https://sdc-china.github.io/IDA-doc

---

## Appendix: notes

The following notes come from the original README. They are kept here, shortened, as pointers.

**Scenario folder layout** (marked "to be revised" in the original). Create one folder per scenario, with a `code` and an `outputdata` sub-folder:

```
mkdir -p <base>/BAWVUTScenarios/VirtualUsersSandboxTip/{code,outputdata}
mkdir -p <base>/BAWVUTScenarios/VirtualUsersSandboxTipBis/{code,outputdata}
```

**References**
- Locust examples: [test_data_management.py](https://github.com/locustio/locust/blob/master/examples/test_data_management.py), [dynamic_user_credentials.py](https://github.com/locustio/locust/blob/master/examples/dynamic_user_credentials.py)
- BPM REST API, task authorization: https://www.ibm.com/docs/en/bpm/8.6.0?topic=SSFPJS_8.6.0/com.ibm.wbpm.bpc.doc/topics/rrestapi_authtasks.htm
- Process Federation Server REST APIs: https://www.ibm.com/docs/en/baw/22.x?topic=server-process-federation-rest-apis

**Process Federation Server (PFS) federated OpenAPI.** On a CP4BA deployment the OpenAPI page is at `https://<cpd-host>/pfs/rest/bpm/federated/openapi/index.html`.

List the federated systems (the metadata returned depends on the system type; a federated deployment typically reports one `SYSTEM_TYPE_WLE` system for BAW and one `SYSTEM_TYPE_CASE` system). Each WLE entry carries the `restUrlPrefix` that the tool uses to rebuild the task URLs (see [Program structure](#file-bawsysbawtaskspy)):

```
curl -X 'GET' 'https://<cpd-host>/pfs/rest/bpm/federated/v1/systems' -H 'accept: application/json'
```

List the tasks through PFS (the same endpoint the tool calls when `BAW_DEPLOYMENT_MODE=PAK_FEDERATED`):

```
curl -X 'GET' 'https://<cpd-host>/pfs/rest/bpm/federated/v1/tasks?interaction=all&processAppName=VirtualUsersSandbox&offset=0&size=25&searchFilter=alfa%20beta%20gamma&filterByCurrentUser=false&calcStats=false&includeAllBusinessData=false' -H 'accept: application/json'
```

(Authentication headers are omitted from these examples, and the host name is replaced by a placeholder.)
