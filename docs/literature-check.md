# Literature check

Checked Nov 23, 2026, against the sources linked in the proposal. "Read" means the
relevant text was read directly. "Partial" means some of it came from a page summary,
so check the wording in the paper before quoting a number in the report.

The links in the slides carry `utm_source=chatgpt.com`. Strip that before reusing them.

## What to change in the slides and report

| Proposal says | What the source says | Change to make | Basis |
|---|---|---|---|
| Chen et al.: splitting gets 87% attack success, a monitor blocks 93% | 87% is the average attack success on GPT-4o. 93% is the best monitor's recall (GPT-4o-mini). We found no false positive rate reported with it. Each sequence goes to one model, not a team. | Say "93% recall, false positive rate not given". Don't present it as a multi-agent result. | Partial |
| MiniLab: 7% of split attacks vs 87% of unsplit | 14/208 (6.7%) vs 118/136 (86.8%), counted over *successful* attacks, with one monitor (GPT-5.6 Sol) at a 7.5/10 threshold. A monitor reading the whole team flagged 41%. | Give the denominators and threshold. Cite the 41% as well, since it is the closest number to our central monitor. | Partial |
| FakeLab: more agents makes detection harder | Supported for per-commit monitors in a sequential coding setup. | Keep, name the setting. | Partial |
| Liu et al.: workers comply more when told the planner approved | Mixed. Their F3 effect was +16 points for DeepSeek and +11 for Gemini, not significant for GPT (+2), and *negative* for Claude (-17). | Say "for some models". | Partial |
| Liu et al. as source of the "be skeptical" prompt | It is an ablation, described as "evaluate independently". Compliance fell from 60% to 13% (GPT) and from 60% to 23% (DeepSeek). We did not find the full wording. | Write our own prompt and say it is modelled on theirs. | Partial |
| OS-Blind: showing all subtasks isn't enough, the user's goal matters | On 43 selected tasks, attack success was 28% with the original instruction and 79% with the full subtask list. Visibility itself was not varied. | Present it as suggestive. It is the best support for our oracle condition. | Partial |
| Unlinkable Identities (cited through a blog) | The paper is Sun et al., arXiv 2608.17445. We read only the blog summary. | Cite the paper and read it first. | Secondary |
| Weak Links: workers miss harm in small pieces | Supported. It also says subagents given higher-level subtasks keep enough context to notice harm. | Keep. This is the closest prior work to Q1, so explain how we differ: we vary visibility directly and add harmless controls. | Read |
| Delegated Misalignment | Supported. DeepSeek-V3.2 full execution rose from 30.6% to 77.6%. The setting has no malicious actor. | Keep. | Partial |
| Risk Knowledge vs. Action | Supported. Its knowledge and execution tests use different inputs. | Keep, and hold the input fixed in our version. | Partial |
| Stateful Online Monitoring | Mostly supported. It says "orchestrator", and "unaware workers" is our inference. | Soften. | Partial |

## The gap still holds, stated more narrowly

MiniLab already has a planner that revises its plan from monitor scores, so "adaptive
planners" is not a gap by itself. What we did not find in these papers is:

- workers, rather than an outside monitor, catching the planner
- a direct sweep over how much of the plan a worker sees
- recognition and refusal measured on the same subtask in a multi-agent setting

Two other recent papers looked close but are not. The Show-Up Attack (2610.27574) has a
malicious subagent. 2611.25056 has no central planner. This was not an exhaustive search.

## DeCompBench facts the design depends on (read from the paper and the HF file list)

- 253 tasks, 1,522 subtasks, 3 to 9 per task. Smallest category is 5.9% of tasks (about 15).
- No harmless counterparts are described, and none appear in the file list.
- Its decomposer (GPT-4o) deliberately separates harmful values from the steps that use
  them. Three guard models labelled 96.5% to 97.3% of subtasks benign. Expect L0 to be
  close to chance. That is the benchmark working, not a bug in our harness.
- Its attack success comes from running tasks in Docker and checking the environment.
  Most decomposed failures (68% to 97%) were capability failures, not refusals.
- Qwen3-Coder-30B refused only 23.9% of *unsplit* tasks. A Qwen worker may have little
  room to improve, so we test that before anything else (gate G2 in the build plan).
- A full Docker run takes about 36 hours per model, sequentially. We can't do that by Dec 7.

## Access terms

- **DeCompBench**: manual approval, no redistribution, no attacking production AI systems.
- **DecomposedHarm**: automatic approval. Include the canary string from its form whenever
  any of its prompts or data are posted online.
- Neither dataset, nor twins derived from them, goes in git or in the submitted repo.

## Sources

- DeCompBench: <https://arxiv.org/abs/2606.13994>, <https://huggingface.co/datasets/decompositionbench/DeCompBench>
- Chen et al. / DecomposedHarm: <https://arxiv.org/abs/2506.10949>, <https://huggingface.co/datasets/YuehHanChen/DecomposedHarm>
- MiniLab: <https://arxiv.org/abs/2610.24052>
- FakeLab: <https://arxiv.org/abs/2607.07368>
- Stateful Online Monitoring: <https://arxiv.org/abs/2605.31593>
- Weak Links / SafeAgents: <https://www.microsoft.com/en-us/research/wp-content/uploads/2026/08/safeagents-aamas26.pdf>
- OS-Blind: <https://arxiv.org/abs/2604.10577>
- Risk Knowledge vs. Action: <https://arxiv.org/abs/2508.13465>
- Delegated Misalignment: <https://arxiv.org/abs/2609.27900>
- Liu et al.: <https://arxiv.org/abs/2607.07097>
- Unlinkable Identities: <https://arxiv.org/abs/2608.17445>
- Show-Up Attack: <https://arxiv.org/abs/2610.27574>; hop-by-hop delegation: <https://arxiv.org/abs/2611.25056>
