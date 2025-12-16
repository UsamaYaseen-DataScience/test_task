## Python Engineer – LLM Team Test Task

### High-Level Goal

Design and implement a **minimal but production-minded LLM “Agent Execution Core” in Python** that can:

- Safely run tools.
- Track state across steps.
- Expose a simple HTTP API that an AI CEO / Operator could call inside the OI (Sovereign AI & $OI Ecosystem).

The focus is on:

- **Clean Python architecture**.
- **Robust reasoning / tooling abstractions**.
- **Readiness to plug into decentralized infra and AI-native products** (e.g., on-chain tools, governance tools, $OI accounting tools).

---

### Core Product You Need to Build

A **Python service** that:

- **Accepts** a natural-language task request and a list of available tools (with schemas).
- **Uses an LLM** to choose and sequence tools, maintaining a **minimal agent state** (memory of prior steps and results).
- **Exposes a simple HTTP API** that another system (e.g., an AI CEO orchestration layer) can call to execute tasks and retrieve **structured results**.

No real on-chain / decentralized integration is required for this task, but the design should be **clearly extensible** to:

- On-chain tools.
- Governance tools.
- $OI accounting tools.

---

### Requirements

#### 1. Core Agent Functionality

Implement an `Agent` class in Python that:

- **Inputs**:
  - `user_goal`: natural-language description of what the user wants.
  - `context` (optional): any extra context / background.
  - `tool_definitions`: a set of tools, each with:
    - `name`
    - `description`
    - input schema
- **Behavior**:
  - Chooses which tool(s) to call and **in what order**, using an **LLM backend**.
    - LLM backend can be OpenAI-style, mocked or real.
    - Must be **abstracted behind a client interface**.
  - Maintains a **step-by-step execution trace**:
    - Tool calls.
    - Arguments.
    - Results.
    - Intermediate reasoning steps.
      - You can redact the actual LLM “thoughts” but should **preserve the structure**.
  - **Output**:
    - Returns a **final structured result object**:
      - `status`
      - `output`
      - `trace`

#### 2. Tools

Implement **at least 3 concrete tools**:

- **WebSearchTool**

  - Input: a query string.
  - Output: a mocked or real **search result summary list**.
- **MathTool**

  - Evaluates **safe arithmetic expressions**.
  - Must include **input validation** and **error handling**.
- **GovernanceNoteTool**

  - Appends a short **“governance note”** (string) into a simple **in-memory store** keyed by `proposal_id`.

---

### System / HTTP API

Wrap the Agent in a minimal HTTP API (FastAPI or similar).

Implement:

- **POST** `/run-task`

  - **Body**:
    ```json
    {
      "goal": "string",
      "context": "optional string or object",
      "tools": ["optional", "list", "of", "tool_names"]
    }
    ```
  - **Returns**:
    - Final result object **plus execution trace**.
- **GET** `/governance-notes/{proposal_id}`

  - Returns **all notes** stored for that `proposal_id`.

The service should be **runnable locally via a single uvicorn (or similar) command**.

---

### Architecture & Code Quality Expectations

- **Execution Infrastructure**

  - The agent core must be designed to be **runnable via Trigger.dev** (orchestration framework).
  - The service should expose **clear execution entrypoints** suitable for job scheduling and reliability.
- **Clean, modular Python architecture**

  - Separate modules for:
    - `agent` core.
    - `tools`.
    - `api` layer.
    - `llm` client abstraction.
  - Use **type hints** and **basic docstrings** for public methods.
  - Provide **clear error handling paths**:
    - Tool call fails.
    - LLM call fails.
    - Invalid input, etc.
- **LLM Client Abstraction**

  - Must be **abstracted behind an interface** so it can later be swapped for an internal “Sovereign AI CEO” model.
  - For this task, the client **must use the Vercel AI SDK (v5 or later)** as the underlying communication layer with the LLM backend (e.g., OpenAI-compatible).

---

### UX / Agent Behavior Expectations

The Agent should:

- Decide **when to call tools vs. answer directly**.
- Be able to **call multiple tools in sequence** to achieve a goal.
  - Example: `WebSearchTool` → `MathTool` → `GovernanceNoteTool`.
- Provide **clear, machine-readable traces** that are suitable for later analysis by an AI CEO / orchestration layer.

You **may** use AI coding assistants to speed up development.

---

### Deliverables

GitHub repository containing:

- **Source code** for the Python service:

  - Agent core.
  - Tools.
  - API layer.
- **Short README** including:

  - High-level architecture diagram or description.
  - How to run the service locally.
  - How to run **2–3 example tasks** demonstrating:
    - Single-tool usage.
    - Multi-step, multi-tool usage.
    - `GovernanceNoteTool` usage (e.g., adding notes to a “proposal”).
- **Optional but strongly preferred**:

  - A minimal **Dockerfile** and instructions to run via Docker.
  - A brief note on how you would extend this core to:
    - Integrate with **decentralized infra** (e.g., on-chain tools).
    - Plug into an **AI-led organization** (e.g., periodic scheduled tasks, automated governance workflows).
- **Access / Secrets Handling**:

  - Share the GitHub repo with the recruiting contact.
  - Include any environment variable expectations (e.g., LLM API keys) in a `.env.example` file **only**.
  - Do **not** commit real secrets.

---

### Constraints

- **Timebox**: Aim to complete within **24 hours** from receiving the task.
- You may use **any Python web framework** (FastAPI preferred).
- You may use **any LLM backend**, as long as the abstraction is clean and it uses **Vercel AI SDK v5+** under the hood.
- No need to overbuild any UI; focus on:

  - Backend architecture.
  - Agent design.
  - Clarity of reasoning traces, aligned with an AI-led, sovereign-intelligence-oriented stack.

  [ ]
  1

      Automatic Zoom                   Actual Size                   Page Fit                   Page Width                                      50%                   75%                   100%                   125%                   150%                   200%                   300%                   400%

  TestTask:PythonEngineer-LLMTeamO.Foundation/O.XYZ–SovereignAI&$OIEcosystemOverviewYourtaskistodesignandimplementaminimalbutproduction-mindedLLM“AgentExecutionCore”inPythonthatcansafelyruntools,trackstate,andexposeasimpleAPIthatanAICEO/OperatorcoulduseinsidetheOEcosystem.ThefocusisoncleanPythonarchitecture,robustreasoning/toolingabstractions,andreadinesstoplugintodecentralizedinfraandAI-nativeproducts.GoalBuildaPythonservicethat:●Acceptsanatural-languagetaskrequestandalistofavailabletools(withschemas).●UsesanLLMtochooseandsequencetools,maintainingaminimalagentstate(memoryofpriorstepsandresults).●ExposesasimpleHTTPAPIthatanothersystem(e.g.,anAICEOorchestrationlayer)cancalltoexecutetasksandretrievestructuredresults.Thetaskdoesnotrequireintegrationwithrealonchainordecentralizedinfra,butthedesignshouldclearlybereadyforextensionintotheOEcosystem(e.g.,onchaintools,governancetools,$OIaccountingtools).RequirementsCoreFunctionality●ImplementanAgentclassinPythonthat:●Accepts:usergoal,optionalcontext,andasetoftooldefinitions(name,description,inputschema).●Chooseswhichtool(s)tocallandinwhatorderusinganLLMbackend(canbeOpenAI-style;mockorrealisfineaslongasitisabstracted).●Maintainsastep-by-stepexecutiontrace:toolcalls,arguments,results,andintermediatereasoningsteps(youcanredacttheactualLLM“thoughts”butpreservestructure).●Returnsafinalstructuredresultobject(status,output,trace).●Implementatleast3concretetools:●WebSearchTool:givenaquerystring,returnsamockedorrealsearchresultsummarylist.

  ●MathTool:evaluatessafearithmeticexpressions,withinputvalidationanderrorhandling.●GovernanceNoteTool:appendsashort“governancenote”(string)intoasimplein-memorystorekeyedby“proposal_id”.System/API●WraptheAgentinaminimalHTTPAPI(FastAPIorsimilar):●POST/run-task–body:{"goal":str,"context":optional,"tools":optionallistoftoolnames}returnsfinalresult+trace.●GET/governance-notes/{proposal_id}–returnsallnotesforthatproposal.●Theserviceshouldberunnablelocallyviaasingleuvicorn(orsimilar)command.Architecture&CodeQuality●ExecutionInfrastructure:TheagentcoremustbedesignedtoberunnableviaorchestrationframeworkTrigger.dev.Theserviceshouldexposeclearexecutionentrypointsforjobschedulingandreliability.●Clean,modularPythonarchitecture:●Separatemodulesfor:agentcore,tools,APIlayer,andLLMclientabstraction.●Typehintsandbasicdocstringsforpublicmethods. ●Clearerrorhandlingpaths(e.g.,toolcallfails,LLMcallfails,invalidinput).●TheLLMclientmustbeabstractedbehindaninterfacesoitcanlaterbeswappedforaninternal“SovereignAICEO”model.Forthistask,theclientmustusetheVercelAISDK(v5orlater)astheunderlyingcommunicationlayerwiththeLLMbackend(e.g.,OpenAI-compatible).●UX/BehaviorExpectations●Theagentshould:●Decidewhentocalltoolsvs.answerdirectly.●Beabletocallmultipletoolsinsequencetoachieveagoal(e.g.,search+math+governancenote).●Provideclear,machine-readabletracessuitableforlateranalysisbyanAICEOlayer.●YoumayuseanyAIcodingassistantstospeedupdevelopment.Deliverables●GitHubrepositorycontaining:●SourcecodeforthePythonservice(agentcore,tools,API).●AshortREADMEthatincludes:●High-levelarchitecturediagramordescription.

  [](http://trigger.dev/ "http://trigger.dev/")

  ●Howtoruntheservicelocally.●Howtorun2–3exampletasksthatdemonstrate:●Single-toolusage.●Multi-step,multi-toolusage.●GovernanceNoteToolusage(e.g.,addingnotestoa“proposal”).●Optionalbutstronglypreferred:●AminimalDockerfileandinstructionstorunviaDocker.●Abriefnoteonhowyouwouldextendthiscoreto:●Integratewithdecentralizedinfra(e.g.,onchaintools).●Plugintoan“AI-ledorganization”(e.g.,periodicscheduledtasksorautomatedgovernanceworkflows).●Access:●SharetheGitHubrepowiththerecruitingcontactprovided.●Includeanyenvironmentvariableexpectations(e.g.,LLMAPIkeys)in.env.exampleonly,notcommittedsecrets.Constraints●Timebox:Aimtocompletewithin24hoursfromreceivingthetask.●YoumayuseanyPythonwebframework(FastAPIpreferred)andanyLLMbackendaslongastheabstractionisclean.●NoneedtooverbuildUI;focusisonbackendarchitecture,agentdesign,andclarityofreasoningtracesalignedwithanAI-led,sovereign-intelligence-orientedstack.
