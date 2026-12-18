"""
Generate Wayground / Quizizz-format quiz spreadsheets for the FT Optix training.

One spreadsheet per training day (day1 ... day4). Questions are defined in this file.

Wayground spreadsheet schema (11 columns):
  Question Text | Question Type | Option 1 | Option 2 | Option 3 | Option 4 | Option 5
  | Correct Answer | Time in seconds | Image Link | Answer explanation

Question Types used here:
  Multiple Choice      -> Correct Answer = single index (1-5)
  Checkbox             -> Correct Answer = comma-separated indices, e.g. "1,2,3"
  Fill-in-the-Blank    -> Options 1..5 hold accepted answers; Correct Answer left blank
"""
from pathlib import Path
import openpyxl

OUT = Path(__file__).parent
HEADER = [
    "Question Text", "Question Type",
    "Option 1", "Option 2", "Option 3", "Option 4", "Option 5",
    "Correct Answer", "Time in seconds", "Image Link", "Answer explanation",
]


def mc(q, opts, correct, secs, expl, img=""):
    """Multiple Choice (one correct). `correct` is 1-based index."""
    return [q, "Multiple Choice"] + (opts + [""] * 5)[:5] + [str(correct), secs, img, expl]


def cb(q, opts, correct_list, secs, expl, img=""):
    """Checkbox (multi-select). `correct_list` is a list of 1-based indices."""
    return [q, "Checkbox"] + (opts + [""] * 5)[:5] + [",".join(map(str, correct_list)), secs, img, expl]


def fb(q, accepted, secs, expl, img=""):
    """Fill-in-the-Blank. `accepted` is the list of acceptable answers (max 5)."""
    return [q, "Fill-in-the-Blank"] + (list(accepted) + [""] * 5)[:5] + ["", secs, img, expl]


# ========================================================================
# DAY 1  -  15-minute basics quiz (M00 Architecture + M01 IDE)
# 8 questions @ ~90 s avg
# ========================================================================
day1 = [
    mc(
        "Which two main software components make up the FactoryTalk Optix ecosystem on the developer's side?",
        ["Studio + Browser", "Studio + Runtime", "Designer + Emulator", "IDE + Server", "Studio + WebIDE"],
        2, 60,
        "FT Optix is built around two pieces: Studio (the IDE used at design time) and the Runtime "
        "(the engine that executes the deployed application on the target). Update Server and License "
        "Manager are runtime-side tools, not the main components."
    ),
    mc(
        "How is an FT Optix Runtime license measured?",
        ["Per tag", "Per concurrent user", "Per feature, in tokens", "Per CPU core", "Per device only"],
        3, 60,
        "Optix licensing is feature-based and counted in TOKENS. The license size (XS/S/M/L/XL/UNL) "
        "defines how many tokens are available; each enabled feature (Native UI, Web UI, OPC-UA Server, "
        "DataLogger, etc.) consumes one or more tokens. The number of PLC tags exchanged is NOT counted."
    ),
    cb(
        "A small HMI uses Native UI + Alarms (with history) + a Comm Driver to one PLC. "
        "Which features must be COUNTED in the token budget? (select all that apply)",
        ["Native UI", "Alarms", "Event Logger", "Embedded Database", "Comm Driver (1 station)"],
        [1, 2, 3, 4, 5], 90,
        "Alarms WITH history depend on the Event Logger (+1 token) and at least one Database (+1 token). "
        "Each of those is billed separately, so the total is 5 tokens — matching the M00 Sizing Example. "
        "Forgetting the dependencies is one of the most common license-sizing mistakes."
    ),
    mc(
        "Which Studio edition is REQUIRED to use Git version control and the Web-based IDE (WebIDE)?",
        ["Standard (Free)", "Pro (Subscription)", "Community", "Enterprise", "Both Standard and Pro"],
        2, 45,
        "Standard is free and includes the full design experience, but Git-based collaboration and the "
        "WebIDE (cloud Studio) require a Pro annual subscription per user."
    ),
    fb(
        "Where in FactoryTalk Hub do you assign Studio entitlements to a user inside an organization? "
        "(give the exact menu name)",
        ["Entitlements", "Entitlements menu", "entitlements"], 90,
        "Licenses in the FactoryTalk ecosystem are called ENTITLEMENTS. They are assigned to a user "
        "from the Entitlements menu of FactoryTalk Hub. Studio entitlements can be self-assigned by users "
        "of the organization and released when no longer needed."
    ),
    mc(
        "Which of the 6 IDE areas is the Catalog of native and custom types used to instantiate "
        "objects via drag & drop?",
        ["Project View", "Properties Panel", "Types View", "Events Panel", "Wizards"],
        3, 60,
        "The Types View groups Native types (Basic User Controls, Optix Types, Companion Specs like "
        "PackML/DI/TMC) and your Custom Types. Drag from the Types View into the Project View / screen "
        "to create instances. The Project View is the navigation tree; Properties is for editing values."
    ),
    mc(
        "Which Project Template should be chosen to create an empty project with no pre-built content "
        "(Advanced mode only)?",
        ["Default", "OptixPanel", "Blank", "Web", "Mobile"],
        3, 45,
        "The Blank template starts from scratch and is meant for advanced developers. The Default "
        "template is recommended for most projects; OptixPanel includes widgets/layouts optimized for "
        "OptixPanel hardware. Template choice does NOT restrict the deployment target."
    ),
    mc(
        "What is the safe rule about the default folders shown in the Project View?",
        [
            "You can rename them but not move them",
            "You can move them but not rename them",
            "Do NOT move or rename them",
            "Rename freely; Studio updates references automatically",
            "They only exist for the Default template",
        ],
        3, 45,
        "Default project folders (UI, Model, Net, Loggers, Alarms, etc.) are referenced by name across "
        "the project. Moving or renaming them can break the project. Create your OWN sub-folders "
        "underneath them instead."
    ),
]

# ========================================================================
# DAY 2  -  30-minute quiz  (M02 Comm Drivers, M03 UI, M04 Dynamic Links,
#           M05 OOP / Aliases, M06 Events)
# 15 questions @ ~120 s avg
# ========================================================================
day2 = [
    mc(
        "When importing tags from a Logix controller via the RA-EthernetIP driver, which file format "
        "is typically used?",
        ["CSV", "L5X", "L5K", "ACD", "XML schema"],
        2, 60,
        "Tags are imported from an L5X export of the Logix project (Studio 5000 -> File -> Save As -> "
        "L5X). ACD is the binary project, not used for tag import. CSV is supported only for some drivers."
    ),
    mc(
        "Which is the correct order to bring PLC tags into an Optix screen?",
        [
            "Place widgets -> create driver -> import tags -> bind",
            "Create driver/station -> import tags -> drag tag into Model -> bind on widget",
            "Import L5X -> create widget -> tags appear automatically",
            "Bind widget -> Studio prompts you to create a driver",
            "Tags must be created manually one by one",
        ],
        2, 90,
        "First create the Communication Driver and station (e.g. RA-EthernetIP / Logix), then run the "
        "Tag Importer to bring tags into the Net node. Drag/drop relevant tags into the Model, then "
        "bind UI widgets to Model variables (NEVER bind UI directly to Net for production projects)."
    ),
    mc(
        "What is the recommended layout type to build a screen that adapts to multiple resolutions?",
        ["AbsoluteLayout", "Grid (rows/columns with weights)", "StackPanel only", "Canvas",
         "FlowLayout"],
        2, 60,
        "A Grid with row/column definitions (using weights / star-sizing) makes the layout responsive. "
        "Pure absolute placement freezes positions and breaks on different screen sizes. StackPanels are "
        "useful for one-dimensional flows but limit responsive 2D layouts."
    ),
    cb(
        "Which of the following are valid DynamicLink modes in FT Optix? (select all that apply)",
        ["Variable (direct)", "Indexed", "Key-Value", "Linear conversion", "Conditional / Expression"],
        [1, 2, 3, 4, 5], 90,
        "All five are valid DynamicLink modes: a direct variable bind, Indexed (lookup by integer index), "
        "Key-Value (lookup by string/value), Linear (y = m*x + q scaling) and Conditional/Expression "
        "for free-form logic. They cover the M04 hands-on (Indexed Link, Key-Value Color, Key-Value "
        "String, Linear)."
    ),
    mc(
        "An Alias is best described as:",
        [
            "A renamed copy of a variable",
            "A typed reference (placeholder) inside a Type, resolved at instance level",
            "A network shortcut to a remote node",
            "A read-only constant",
            "A C# extension method",
        ],
        2, 90,
        "An Alias declares a TYPED reference (e.g. 'Motor') inside a custom Type. Each instance of that "
        "Type then points the Alias to the concrete node it should operate on. This is what makes Types "
        "reusable and composable without hard-coded paths."
    ),
    mc(
        "In OOP terms, what happens when you change a Type definition in Optix?",
        [
            "Existing instances keep the old definition",
            "All existing instances are updated automatically",
            "Studio refuses the edit if any instance exists",
            "Only new instances inherit the change",
            "Instances must be deleted and recreated",
        ],
        2, 75,
        "Optix follows classical OOP: editing a Type propagates the change to ALL existing instances. "
        "This is the core benefit of building reusable Types — fix once, fix everywhere. Aliases let "
        "each instance still target different underlying data."
    ),
    mc(
        "Which Optix object lets you trigger a piece of NetLogic when a property of another object "
        "changes?",
        ["VariableChange event", "DataBindObserver", "PollingTask", "Alarm trigger", "Timer"],
        1, 75,
        "Variables (and many other objects) expose a VariableChange event in the Events Panel. Bind a "
        "Method or Command to it to react to value changes. PeriodicTask is for time-based polling; "
        "Alarms react to threshold conditions, not arbitrary property changes."
    ),
    mc(
        "What is the difference between a Command and a Method in the Events Panel?",
        [
            "Commands are async; Methods are sync",
            "Commands are predefined actions (SetValue, CallMethod, InvokeDialog...); Methods call "
            "C# NetLogic functions",
            "Methods only run at design-time",
            "Commands require a Pro license",
            "There is no difference",
        ],
        2, 75,
        "Commands are a fixed catalog of declarative actions wired in the editor (no code). Methods "
        "invoke a custom C# function defined in a NetLogic. For simple UI behaviour use Commands; for "
        "complex logic, write a NetLogic Method."
    ),
    fb(
        "Name the Optix object that is dragged onto a screen and bound to a Variable to draw a "
        "real-time chart from a DataLogger.",
        ["TrendPen", "Trend", "Historical Trend", "Trends"], 90,
        "The Trend widget plots variables over time using TrendPens. For historical playback configure "
        "it to read from a DataLogger; for live values bind directly to variables. Each curve is a "
        "TrendPen child of the Trend."
    ),
    mc(
        "Best practice for binding UI widgets to PLC tags is:",
        [
            "Bind the UI widget directly to the Net (driver) variable",
            "Bind UI to a Model variable, which mirrors the Net variable via a DynamicLink",
            "Use only NetLogic to read tags",
            "Copy the value to a Session Variable in every screen",
            "It does not matter for performance",
        ],
        2, 90,
        "Always go through the Model layer: PLC -> Net (driver) -> Model variable -> UI binding. This "
        "decouples the UI from the comm driver, allows offline UI work, simplifies refactoring and "
        "enables reuse with different controllers."
    ),
    cb(
        "Which of these are converters/transformations available on a DynamicLink in Optix? "
        "(select all that apply)",
        ["Linear", "Expression", "Conditional", "Bit Selector", "Indexed"],
        [1, 2, 3, 4, 5], 90,
        "All five are common DynamicLink conversion modes. Bit Selector extracts a single bit from a "
        "numeric variable (handy for status words). Expression and Conditional cover free-form formulas "
        "and if/then branches respectively."
    ),
    mc(
        "Which property must be set on a NavigationPanel button to switch the content of the central "
        "area?",
        ["TargetScreen", "ContentTarget", "PageTo show", "ScreenName", "TargetURL"],
        1, 60,
        "Each NavigationPanel item references a TargetScreen. The NavigationPanel switches the central "
        "ScreenContainer to that screen on click. (Exact property name may vary slightly with version; "
        "the concept of a target-screen reference is what matters.)"
    ),
    mc(
        "When using the Polymorphism feature shown in M05 (a 'MotorWidget' driven by an Alias), what "
        "happens at runtime?",
        [
            "Each MotorWidget instance shows the data of the Motor instance assigned to its Alias",
            "All MotorWidgets show the same data",
            "The widget refreshes only on screen open",
            "Aliases are evaluated only at design time",
            "It requires a NetLogic per widget",
        ],
        1, 75,
        "The Alias is resolved per instance, so every MotorWidget renders the data of its OWN assigned "
        "Motor object. This is the building block for reusable equipment widgets and is one of the most "
        "powerful design patterns in Optix."
    ),
    mc(
        "Which event is best suited to run a NetLogic Method when the user clicks a Button?",
        ["Loaded", "MouseClick", "ValueChanged", "Triggered", "OnRender"],
        2, 45,
        "Buttons expose a MouseClick event. Bind a Method (or a Command) to it from the Events Panel. "
        "Loaded fires once when the screen is loaded; ValueChanged is for variables/inputs; Triggered "
        "is on Timers."
    ),
    mc(
        "A 'Sequential Animation' built with Events and a Timer is best used for:",
        [
            "Heavy data processing on the UI thread",
            "Multi-step visual feedback (e.g. blinking + colour change + move)",
            "Replacing all NetLogic in the project",
            "Generating reports",
            "Communicating with the PLC",
        ],
        2, 60,
        "Sequential Animations chain visual steps (color, position, opacity, etc.) using Timer-driven "
        "events to deliver feedback to the operator. Heavy logic should stay in NetLogic / RuntimeNet, "
        "not in UI animations."
    ),
]

# ========================================================================
# DAY 3  -  30-minute quiz  (M07 Data, M08 Alarms/Recipes, M09 Users,
#           M10 OPC-UA, M11 Deployment)
# 15 questions @ ~120 s avg
# ========================================================================
day3 = [
    mc(
        "Which database engine powers the Embedded Database (Store) in FT Optix?",
        ["MySQL", "PostgreSQL", "SQLite", "Microsoft SQL Server", "InfluxDB"],
        3, 60,
        "The Embedded Database is SQLite. Use it for self-contained apps; for high-volume or multi-app "
        "scenarios switch to ODBC (SQL Server, MySQL, PostgreSQL) or InfluxDB for time-series."
    ),
    mc(
        "In the Optix Store, which SQL dialect is supported by the Embedded engine?",
        [
            "T-SQL extensions",
            "MySQL-specific functions",
            "SQLite SQL (a subset of standard SQL)",
            "Oracle PL/SQL",
            "InfluxQL only",
        ],
        3, 60,
        "Embedded means SQLite, which supports its own SQL dialect — close to standard SQL but with "
        "specific type-affinity rules. Avoid vendor extensions; for advanced features use ODBC against "
        "a full RDBMS."
    ),
    mc(
        "What is the minimum set of Optix objects to LOG a variable to history?",
        [
            "Just a Variable",
            "DataLogger only",
            "DataLogger + Database (Store)",
            "Trend + Database",
            "EventLogger + Database",
        ],
        3, 75,
        "A DataLogger needs at least one Store (Database) configured to persist samples. The Trend then "
        "renders historic data from that Store. Without a Store the DataLogger has nowhere to write."
    ),
    cb(
        "Which Alarm types are available natively in FT Optix? (select all that apply)",
        ["Digital", "Level (Limit)", "Rate of Change", "Deviation", "Discrepancy"],
        [1, 2, 3, 4, 5], 90,
        "Optix supports Digital, Level (Limit), Rate of Change, Deviation, and Discrepancy alarms. "
        "Rate of Change activates when the change rate of the value reaches one or more configured "
        "limits (verified against the official Alarm types documentation)."
    ),
    mc(
        "What is required to persist Alarm HISTORY (so the operator can query past alarms)?",
        [
            "Just enable Alarms",
            "Alarms + EventLogger + Database",
            "Alarms + Trend + Store",
            "AuditTrail",
            "Recipes + Database",
        ],
        2, 75,
        "Alarms generate live state. To keep an audit-able history you need an EventLogger configured "
        "to a Store. This is also why the token budget for 'Alarms with history' is Alarms + EventLogger "
        "+ Database (3 tokens, not 1)."
    ),
    mc(
        "A Recipe Schema is best described as:",
        [
            "The values written to the PLC for one product",
            "The TEMPLATE/structure that defines which fields a recipe contains",
            "A backup of the Optix project",
            "A type of UI screen",
            "A NetLogic class",
        ],
        2, 60,
        "The Schema is the structural definition (fields, types, target tags). A Recipe (instance) holds "
        "concrete values for those fields. Many recipes share one schema — that is the whole point of "
        "the schema/instance separation."
    ),
    mc(
        "Which Optix object exposes a UI to log in / log out users at runtime?",
        ["LoginButton", "User Editor widget", "AuthGate", "LoginForm widget", "User Login dialog"],
        4, 60,
        "Use the built-in LoginForm widget (or build your own using NetLogic + the Users API). The "
        "User Editor is a designer-side tool to manage the user database, not a runtime login screen."
    ),
    cb(
        "Which security mechanisms can FT Optix use for user authentication? "
        "(select all that apply)",
        ["Local Users database", "Active Directory / LDAP", "OAuth2", "OPC-UA token", "Domain Auth"],
        [1, 2, 3, 5], 90,
        "Optix supports Local users, Active Directory / LDAP, OAuth2 and the broader 'Domain Auth' "
        "feature. 'OPC-UA token' is not an authentication mechanism — OPC-UA uses certificates, "
        "username/password or anonymous depending on the endpoint policy."
    ),
    mc(
        "When you act as an OPC-UA SERVER, the value of 'NodesToPublish' must reference:",
        [
            "Net (driver) variables only",
            "The exact nodes you want to expose, typed as NodePointers",
            "The whole Model node",
            "A NetLogic class",
            "Companion Spec nodes only",
        ],
        2, 90,
        "NodesToPublish is a list of NodePointer references to the exact nodes you want exposed by your "
        "OPC-UA server. A common bug (documented in repo memory) is using a wrong path or wrong "
        "NodePointer type and silently publishing nothing."
    ),
    mc(
        "Which security mode requires the OPC-UA SERVER to ALWAYS present a certificate?",
        [
            "None / Anonymous only",
            "Sign and SignAndEncrypt",
            "Only when the client requests it",
            "Never — certificates are optional",
            "Only with username/password",
        ],
        2, 90,
        "For Sign and SignAndEncrypt the server MUST present a certificate so the client can verify it. "
        "Even in 'None' the server may still send a certificate (depending on endpoint config), but "
        "encryption/signing is what makes it strictly required."
    ),
    mc(
        "When you Deploy to the Emulator, where does the Runtime actually execute?",
        [
            "On the target HMI panel",
            "In the cloud",
            "Locally on the developer PC",
            "Inside Studio's process",
            "On the Update Server",
        ],
        3, 60,
        "The Emulator runs the compiled application on the developer PC for fast iteration. Transfer to "
        "Target deploys to the actual HMI / iPC via the Update Server installed on that target."
    ),
    mc(
        "What does enabling 'Encryption' at deployment time imply?",
        [
            "Only YAML files are encrypted",
            "The deployed application package is encrypted with a hardware-bound key on the target",
            "The Runtime asks for a password at every start",
            "The project source code is sent to the cloud for encryption",
            "Network traffic is automatically encrypted",
        ],
        2, 90,
        "Encryption uses a HARDWARE-BASED key bound to the target. The whole deployed package (YAML, "
        "NetLogic assemblies, ProjectFiles) is encrypted on disk and cannot be moved to a different "
        "device. Only the local UpdateServer can decrypt and update it."
    ),
    mc(
        "On a Windows iPC, the standard way to make the Runtime auto-start at user login is:",
        [
            "Register a Windows service manually",
            "Put a shortcut to the application in shell:startup",
            "Edit the registry HKCU\\Run",
            "Use Task Scheduler with the highest privileges",
            "It auto-starts by default with no configuration",
        ],
        2, 60,
        "Drop a shortcut to the deployed application in the user's shell:startup folder. The Runtime "
        "then launches when the user logs in. Service-based deployment is also possible but is a "
        "different pattern (see M11 / M18 deployment patterns)."
    ),
    mc(
        "Which Optix tool lets you upload a deployed project back from the target for editing?",
        [
            "Source Transfer (when the target stored the source)",
            "Git pull from the target",
            "Manual XML import",
            "Copy the YAML from the target manually",
            "Not possible without rebuilding",
        ],
        1, 75,
        "If 'Source Transfer' was enabled at deployment time, the source is stored alongside the binary "
        "on the target and can be uploaded back via the UpdateServer. Without it you cannot recover the "
        "editable project from a deployed-only package."
    ),
    fb(
        "Which Embedded device type comes with a PRE-INSTALLED Runtime entitlement out of the box?",
        ["OptixPanel", "OptixPanels", "Optix Panel"], 60,
        "OptixPanels (Compact and Standard) ship with a pre-installed entitlement — no manual License "
        "Manager activation required. Open devices (Windows iPCs) must be activated manually via the "
        "License Manager."
    ),
]

# ========================================================================
# DAY 4  -  30-minute quiz  (M12 Loc, M13 Reports, M14 Git, M15 NetLogic,
#           M16 MQTT/REST/Docker, M17 Troubleshooting, M18 Performance,
#           M19 Appendix highlights)
# 15 questions @ ~120 s avg
# ========================================================================
day4 = [
    mc(
        "Which Optix node holds the localized strings used by the UI?",
        ["Locale", "Translations", "Languages", "Resources", "Strings"],
        2, 60,
        "Translations is the central node where each label has one row per supported Locale. The "
        "Translation Editor is a built-in tool; Languages is the list of enabled locales; Locale "
        "represents the runtime session language."
    ),
    mc(
        "To switch ALL widgets between SI and US units at runtime, you change:",
        [
            "Each widget's display format individually",
            "The session Measurement System",
            "The PLC tag scaling",
            "The DataLogger sampling rate",
            "The DynamicLink mode",
        ],
        2, 75,
        "Optix has a Measurement System concept (SI / US / Imperial / Custom). Variables declared with "
        "engineering units are converted automatically based on the active session measurement system, "
        "with no per-widget changes."
    ),
    mc(
        "Which method is the recommended way to GENERATE a PDF report from NetLogic?",
        [
            "report.Print()",
            "report.GeneratePDF(...)",
            "report.Export()",
            "Project.Current.PrintReport(...)",
            "ReportEngine.RenderHtml()",
        ],
        2, 75,
        "Reports expose a GeneratePDF(...) method. Typical use: "
        "Project.Current.Get<Report>(\"UI/Reports/MyReport\").GeneratePDF(<output path>, <params>)."
    ),
    mc(
        "Which command saves the project AND creates a Git commit in one step (Pro only)?",
        ["Save", "Save & Commit", "Push", "Stage", "Sync"],
        2, 60,
        "'Save & Commit' from the Studio toolbar persists the YAML changes to disk AND creates a Git "
        "commit on the local branch. Push then sends commits to the remote (e.g. GitHub)."
    ),
    cb(
        "Which Optix files SHOULD be tracked in Git for an HMI project? (select all that apply)",
        [
            "Project YAML files",
            "ProjectFiles/ (assets used by the project)",
            "NetLogic .cs source files",
            "bin/ and obj/ build output",
            ".vs/ Studio cache",
        ],
        [1, 2, 3], 90,
        "Track project YAML, ProjectFiles assets and NetLogic sources. Build output (bin/obj) and IDE "
        "caches (.vs) must be excluded via .gitignore — they are regenerated and would create huge, "
        "noisy diffs."
    ),
    mc(
        "Which NetLogic type has a runtime instance and reacts to lifecycle events like Start/Stop?",
        ["Design-Time NetLogic", "Runtime NetLogic", "Project Hook", "Static helper", "ExportMethod class"],
        2, 60,
        "Runtime NetLogic instances live for the lifetime of their parent node and expose Start/Stop "
        "(and other) lifecycle hooks. Design-Time NetLogic only runs inside Studio (e.g. ExportMethod "
        "buttons in Properties)."
    ),
    mc(
        "Inside a Runtime NetLogic, what is the difference between Owner and Project.Current?",
        [
            "They are the same",
            "Owner is the NetLogic's parent node; Project.Current is the project root",
            "Owner is read-only; Project.Current is read-write",
            "Owner is async; Project.Current is sync",
            "Project.Current works only in Design-Time",
        ],
        2, 90,
        "Owner = the node that owns this NetLogic (relative navigation, reusable). "
        "Project.Current = the project root (absolute paths). Prefer Owner for reusable libraries; "
        "absolute Project.Current paths break reuse and are a common anti-pattern."
    ),
    mc(
        "Which version of MQTT does the Optix MQTT client/broker comply with?",
        ["3.1", "3.1.1", "5.0", "Sparkplug B only", "Both 3.1.1 and 5.0"],
        3, 60,
        "Per FT Optix 1.7.2 documentation the MQTT support is compliant with MQTT 5.0 (publisher / "
        "subscriber). Sparkplug B is NOT in the current docs."
    ),
    mc(
        "When using Docker to run the FT Optix Runtime, which is the supported base image family?",
        ["Alpine", "Ubuntu 22.04", "Debian 11", "Windows Nano Server", "RHEL 9"],
        2, 75,
        "FT Optix Runtime containers are based on Ubuntu 22.04. Two approaches are documented: an "
        "official image you customise, or a Dockerfile you build from scratch on top of Ubuntu 22.04."
    ),
    mc(
        "What is the FIRST place to look when a Runtime feature behaves unexpectedly?",
        [
            "The Project Browser",
            "The Output Panel / log files",
            "Restart Studio",
            "Ask the user",
            "Re-deploy with encryption disabled",
        ],
        2, 45,
        "Always start with the Output Panel (Studio) and the Runtime log files on the target. Most "
        "issues — bad bindings, missing certificates, license problems, NetLogic exceptions — are "
        "logged with enough detail to point at the cause. M17 covers log paths for Studio, Runtime "
        "and OptixPanel."
    ),
    mc(
        "When attaching a debugger to a running NetLogic, which IDEs are documented to work?",
        [
            "Visual Studio 2022 only",
            "VS Code only",
            "VS Code AND Visual Studio 2022",
            "Notepad++",
            "Studio's built-in debugger",
        ],
        3, 60,
        "Both VS Code and Visual Studio 2022 can attach to the Optix Runtime process. M17 shows the "
        "exact 'attach to process' workflow for both. The Optix IDE itself does not host a debugger."
    ),
    mc(
        "When a deployed Runtime crashes on Windows, which artifact lets you do a post-mortem analysis?",
        [
            "The .optixproject file",
            "The user.log file only",
            "A crash dump (.dmp) plus the cdb_*.txt summary, opened in WinDbg",
            "The Project Diagnostic XML",
            "Nothing — a redeploy is required",
        ],
        3, 90,
        "FT Optix produces a Windows minidump (.dmp) and a paired cdb_*.txt summary on a crash. Open "
        "the .dmp in WinDbg and run !analyze -v for a guided fault analysis. The cdb_ file already "
        "contains the loaded modules and a stack snapshot that often points at the root cause."
    ),
    cb(
        "Which of these are considered Performance BEST PRACTICES per the official documentation? "
        "(select all that apply)",
        [
            "Keep node count under control (use Types instead of duplicates)",
            "Snap UI elements to multiples of 8 pixels",
            "Use one Database for everything regardless of load",
            "Dispose of NetLogic resources (timers, subscriptions) on Stop",
            "Run untyped DynamicLinks for maximum flexibility",
        ],
        [1, 2, 4], 120,
        "Best practices documented in M18 include: control node count via reusable Types; use the "
        "8-pixel UI grid; properly dispose of resources (timers, event handlers, subscriptions) on "
        "Stop to avoid leaks. Sharing one DB regardless of load and running untyped DynamicLinks are "
        "anti-patterns."
    ),
    fb(
        "What is the default extension of a CERTIFICATE FILE used by FT Optix for OPC-UA security?",
        [".der", "der"], 60,
        "Optix stores OPC-UA certificates in DER format (.der). Private keys are typically .pem. The "
        "appendix (M19) clarifies that '.pem == private key' is an oversimplification — .pem is just "
        "a textual encoding container."
    ),
    mc(
        "ODBC databases supported by FT Optix include:",
        [
            "Only SQL Server",
            "Only SQL Server and MySQL",
            "SQL Server, MySQL and PostgreSQL (plus generic ODBC)",
            "Only Oracle",
            "Only InfluxDB (no relational ODBC)",
        ],
        3, 60,
        "Beyond SQL Server and MySQL, PostgreSQL is supported via the official PostgreSQL ODBC driver "
        "and any other DB exposing a 64-bit ODBC driver can be used as a generic ODBC source. The DSN "
        "name in Optix must match the one configured in the Windows ODBC Data Source Administrator."
    ),
]


# ========================================================================
#  Generation
# ========================================================================
def write_xlsx(rows, path: Path, sheet_title: str):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet_title
    ws.append(HEADER)
    for r in rows:
        ws.append(r)
    # Reasonable column widths
    widths = [60, 20, 28, 28, 28, 28, 28, 16, 16, 30, 70]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w
    # Wrap text on the long columns
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = openpyxl.styles.Alignment(wrap_text=True, vertical="top")
    wb.save(path)


def write_answer_key_md(quizzes, path: Path):
    lines = [
        "# FT Optix Training — Quiz Answer Key (Instructor Reference)",
        "",
        "_Generated from `generate_quizzes.py`. Use this during the live review after each quiz._",
        "",
        "## Schedule",
        "",
        "| Day | When | Modules | Quiz | Length |",
        "|-----|------|---------|------|--------|",
        "| 1   | Mon 14:00–18:00 | M00 + M01 (+ start M02) | `day1_basics.xlsx` | 15 min · 8 questions |",
        "| 2   | Tue 8:30–17:30  | M02 → M06               | `day2.xlsx`        | 30 min · 15 questions |",
        "| 3   | Wed 8:30–17:30  | M07 → M11               | `day3.xlsx`        | 30 min · 15 questions |",
        "| 4   | Thu 8:30–17:30  | M12 → M19               | `day4.xlsx`        | 30 min · 15 questions |",
        "",
        "Total: **53 questions / ~1h 45m of quizzing** spread over 4 days.",
        "",
    ]
    for day_label, rows in quizzes:
        lines += [f"## {day_label}", ""]
        for i, (qtext, qtype, *options, correct, secs, _img, expl) in enumerate(rows, start=1):
            opts = [o for o in options if o]
            lines += [f"### Q{i}. {qtext}", "", f"- **Type:** {qtype}  ·  **Time:** {secs}s"]
            if qtype == "Fill-in-the-Blank":
                lines.append(f"- **Accepted answers:** {', '.join(opts)}")
            else:
                # `correct` is "2" (Multiple Choice) or "1,2,3" (Checkbox)
                lines += [f"  {j}. {o}{' ✅' if str(j) in correct.split(',') else ''}" for j, o in enumerate(opts, start=1)]
                lines.append(f"- **Correct:** {correct}")
            lines += ["", f"**Explanation.** {expl}", ""]
        lines += ["---", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def main():
    days = [  # (spreadsheet, sheet title, answer-key heading, questions)
        ("day1_basics.xlsx", "Day1_Basics", "Day 1 — Basics (15 min, M00 + M01)", day1),
        ("day2.xlsx",        "Day2",        "Day 2 — M02 → M06 (30 min)",          day2),
        ("day3.xlsx",        "Day3",        "Day 3 — M07 → M11 (30 min)",          day3),
        ("day4.xlsx",        "Day4",        "Day 4 — M12 → M19 (30 min)",          day4),
    ]
    OUT.mkdir(parents=True, exist_ok=True)
    for filename, sheet_title, _, rows in days:
        write_xlsx(rows, OUT / filename, sheet_title)
    write_answer_key_md([(label, rows) for _, _, label, rows in days], OUT / "ANSWER_KEY.md")
    print("Generated:")
    for filename in [d[0] for d in days] + ["ANSWER_KEY.md"]:
        f = OUT / filename
        print(f"  {f}  ({f.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
