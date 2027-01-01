# Changelog

## [0.19.1](https://github.com/fayers-ai/memory/compare/v0.19.0...v0.19.1) (2027-01-01)


### Miscellaneous Chores

#### deps

* update all non-major dependencies ([#706](https://github.com/fayers-ai/memory/issues/706)) ([0f2379c](https://github.com/fayers-ai/memory/commit/0f2379c1120cbe44e8b2f780aa040615a73a1be6))

## [0.19.0](https://github.com/fayers-ai/memory/compare/v0.18.1...v0.19.0) (2026-12-24)


### Features

* add rename_project and audit misfiled and near-duplicate projects ([#697](https://github.com/fayers-ai/memory/issues/697)) ([ea3ed91](https://github.com/fayers-ai/memory/commit/ea3ed91f00ae88c25f2d777a3ab4e59873b0c405))
* keep the port open across restarts with socket activation ([#696](https://github.com/fayers-ai/memory/issues/696)) ([182ac93](https://github.com/fayers-ai/memory/commit/182ac937d3bb45d9efa2400aa2e0017ac0736860))
* page the read tools with limit, cursor, next_cursor and total ([#691](https://github.com/fayers-ai/memory/issues/691)) ([30f238e](https://github.com/fayers-ai/memory/commit/30f238eb25d7ef943b97c0b3bd5907b44e74bb23))
* review stale in-progress tasks in the heavy dream ([#693](https://github.com/fayers-ai/memory/issues/693)) ([11bf8f4](https://github.com/fayers-ai/memory/commit/11bf8f4b819a574d05b35027bedfa7c3690cc4e3))
* warn when create_entities makes a name close to an existing entity ([#694](https://github.com/fayers-ai/memory/issues/694)) ([acb774e](https://github.com/fayers-ai/memory/commit/acb774ef80677d2035e8fb4a6df5ccb52d6ea715))
* write tool-call spans with only tool name, duration and error to a local file ([#698](https://github.com/fayers-ai/memory/issues/698)) ([8983b16](https://github.com/fayers-ai/memory/commit/8983b16521a37ae0cfe8e067a1f72ccaaea2d333))


### Bug Fixes

* hint a relation target when a pattern entity is created without one ([#688](https://github.com/fayers-ai/memory/issues/688)) ([20c1e4b](https://github.com/fayers-ai/memory/commit/20c1e4b680ebe7087ae2b0527fda0b2d0e5cff9e))
* make the final naming check resolve nested storage modules and run it in just ([#700](https://github.com/fayers-ai/memory/issues/700)) ([b9ebd4e](https://github.com/fayers-ai/memory/commit/b9ebd4eff990cdbb9229fe0e522ea4f0d0efe0b4))
* point the old-server hint at fai-memory restart ([#701](https://github.com/fayers-ai/memory/issues/701)) ([9014b07](https://github.com/fayers-ai/memory/commit/9014b07c9e0accc90f6548a545d95a95d13d0c2f))
* prune old-format backups, skip unchanged ones, make the keep-all window a setting ([#690](https://github.com/fayers-ai/memory/issues/690)) ([84c3e4d](https://github.com/fayers-ai/memory/commit/84c3e4d2eeda450c2ef6e41f62976b914b4ec6fd))
* rotate the server log in the server and stop service managers appending to it ([#692](https://github.com/fayers-ai/memory/issues/692)) ([f212028](https://github.com/fayers-ai/memory/commit/f212028f3c34e5071a3580035297185b5cd1a64a))


### Miscellaneous Chores

#### deps

* lock file maintenance ([#685](https://github.com/fayers-ai/memory/issues/685)) ([5f6892f](https://github.com/fayers-ai/memory/commit/5f6892fecfa6ea189605af553833629636873e99))

## [0.18.1](https://github.com/fayers-ai/memory/compare/v0.18.0...v0.18.1) (2026-12-21)


### Bug Fixes

#### hooks

* import StartupBlock from cline_hooks.plugin_api ([732f342](https://github.com/fayers-ai/memory/commit/732f34249910e934cb1d58bc7e4db55607747375))
* match quoted code-mode tool names that hold a hyphen ([732f342](https://github.com/fayers-ai/memory/commit/732f34249910e934cb1d58bc7e4db55607747375))

#### rules

* drop vars.json variables and frontend names from the memory rules ([732f342](https://github.com/fayers-ai/memory/commit/732f34249910e934cb1d58bc7e4db55607747375))


### Miscellaneous Chores

#### deps

* update all non-major dependencies ([#684](https://github.com/fayers-ai/memory/issues/684)) ([5c1c4c6](https://github.com/fayers-ai/memory/commit/5c1c4c624cc657eff8a76db385137ae257326298))

## [0.18.0](https://github.com/fayers-ai/memory/compare/v0.17.1...v0.18.0) (2026-12-20)


### Features

#### create_entities

* suggest features by keyword for a missing relation target ([#666](https://github.com/fayers-ai/memory/issues/666)) ([49e61b5](https://github.com/fayers-ai/memory/commit/49e61b52a89164bd16b5b1be5421e6135805d97c))


### Miscellaneous Chores

#### deps

* update all non-major dependencies ([#663](https://github.com/fayers-ai/memory/issues/663)) ([76245bb](https://github.com/fayers-ai/memory/commit/76245bb082d44ce6769dc7677427fd28e69e19a4))
* update all non-major dependencies ([#668](https://github.com/fayers-ai/memory/issues/668)) ([b653b64](https://github.com/fayers-ai/memory/commit/b653b6411d45e3eefd7e24abd2968acce27556e9))

## [0.17.1](https://github.com/fayers-ai/memory/compare/v0.17.0...v0.17.1) (2026-12-19)


### Bug Fixes

* resolve the caller's HOME and PATH when used, not at import ([#659](https://github.com/fayers-ai/memory/issues/659)) ([d637411](https://github.com/fayers-ai/memory/commit/d6374113576e25e6a82c762f357c1fae2953597c))

## [0.17.0](https://github.com/fayers-ai/memory/compare/v0.16.0...v0.17.0) (2026-12-18)


### Features

#### ci

* add the retired commit scopes file ([#654](https://github.com/fayers-ai/memory/issues/654)) ([1acbad4](https://github.com/fayers-ai/memory/commit/1acbad4a0feb00c768aa99f0de57fa075cdabfa3))


### Bug Fixes

* tell search results when observations were cut and how to read them ([#649](https://github.com/fayers-ai/memory/issues/649)) ([656e380](https://github.com/fayers-ai/memory/commit/656e3800daeceb984dc9249a1820e39ef8904742))

#### hooks

* shorten the tool-call memory note and skip it for delegates ([#650](https://github.com/fayers-ai/memory/issues/650)) ([0494fa3](https://github.com/fayers-ai/memory/commit/0494fa345b8ef91705c4d002be8d2e2446bb8efd))


### Miscellaneous Chores

* import fai_core frontends from the new definitions.ai path ([#653](https://github.com/fayers-ai/memory/issues/653)) ([06e3fa2](https://github.com/fayers-ai/memory/commit/06e3fa2c07cae88c5a86993796c3c476e03b358c))
* update fai-core and llm-prompts (+1 more) ([#651](https://github.com/fayers-ai/memory/issues/651)) ([593581a](https://github.com/fayers-ai/memory/commit/593581a78d00e493a1735bf0d5885290414c8f72))

## [0.16.0](https://github.com/fayers-ai/memory/compare/v0.15.1...v0.16.0) (2026-12-17)


### Features

* let create_entities take a call-level provenance ([#637](https://github.com/fayers-ai/memory/issues/637)) ([323c3da](https://github.com/fayers-ai/memory/commit/323c3daaa54552704a26fdd3abf76eab5e736741))
* read install targets and the generic install from core ([#638](https://github.com/fayers-ai/memory/issues/638)) ([700abfd](https://github.com/fayers-ai/memory/commit/700abfde4f959e57327a3c0f349af71f4a7ae61c))
* read teardown frontends and MCP config paths from core ([#635](https://github.com/fayers-ai/memory/issues/635)) ([5c742d4](https://github.com/fayers-ai/memory/commit/5c742d44b52e8d87f9d63c167036fd5116da48eb))


### Bug Fixes

* keep the implements link on plan step tasks ([#642](https://github.com/fayers-ai/memory/issues/642)) ([ae171dd](https://github.com/fayers-ai/memory/commit/ae171dda2bcf746d8b255d93e5edf90eb8104643))

#### telemetry

* resolve versions without llm-prompts' resolved_versions ([#641](https://github.com/fayers-ai/memory/issues/641)) ([dd444ab](https://github.com/fayers-ai/memory/commit/dd444abd029fc4357089fcf3f1016c3654496109))

## [0.15.1](https://github.com/fayers-ai/memory/compare/v0.15.0...v0.15.1) (2026-12-16)


### Bug Fixes

* bucket telemetry counts without llm-prompts' bucket ([#632](https://github.com/fayers-ai/memory/issues/632)) ([600c382](https://github.com/fayers-ai/memory/commit/600c382142cd51de8e41c82ce97362ba97198108))
* say a failed create_entities batch created nothing ([#625](https://github.com/fayers-ai/memory/issues/625)) ([c4b25b1](https://github.com/fayers-ai/memory/commit/c4b25b1b8e510deaab914256975040a9a0320206))

#### ci

* measure the benchmark base from the merge ref's first parent ([#633](https://github.com/fayers-ai/memory/issues/633)) ([84e2073](https://github.com/fayers-ai/memory/commit/84e207322502a317db84446637ae03b06ef53890))


### Miscellaneous Chores

#### deps

* lock file maintenance ([#588](https://github.com/fayers-ai/memory/issues/588)) ([13a48cc](https://github.com/fayers-ai/memory/commit/13a48cc91845a2470ef3120cf6267c2ccb7d6271))

## [0.15.0](https://github.com/fayers-ai/memory/compare/v0.14.0...v0.15.0) (2026-12-16)


### ⚠ BREAKING CHANGES

* **capture:** remove the server-side turn capture and distill pass ([#516](https://github.com/fayers-ai/memory/issues/516))

### Features

* let entities link to any tracking reference ([#615](https://github.com/fayers-ai/memory/issues/615)) ([3ce71ab](https://github.com/fayers-ai/memory/commit/3ce71abc3ec860028784ff42ef219af37c29ee62))
* take entityType from the name prefix in create_entities ([#548](https://github.com/fayers-ai/memory/issues/548)) ([aaf99c9](https://github.com/fayers-ai/memory/commit/aaf99c9abfe40a83ff40d137ef8f15032ae3f0eb))

#### add_observations

* accept the legacy batched shape ([#546](https://github.com/fayers-ai/memory/issues/546)) ([d1d166f](https://github.com/fayers-ai/memory/commit/d1d166f28d80e8c64484722248d784600a83e7a7))

#### cli

* add fai-memory and deprecate mcp-memory ([#556](https://github.com/fayers-ai/memory/issues/556)) ([7d11cf4](https://github.com/fayers-ai/memory/commit/7d11cf428b5ce1d3a018bd90a58fa4656867c2c9))

#### hooks

* block add_observations to a missing entity ([#544](https://github.com/fayers-ai/memory/issues/544)) ([22c0f81](https://github.com/fayers-ai/memory/commit/22c0f81d45f3e8bada210dadd9c3ed2898bf4274))
* let writes through between linked projects ([#524](https://github.com/fayers-ai/memory/issues/524)) ([21df470](https://github.com/fayers-ai/memory/commit/21df4707c822f7bc06ed12898788aa0c4ad8f4fa))
* make tool-call input surfacing opt-in ([#540](https://github.com/fayers-ai/memory/issues/540)) ([bfed808](https://github.com/fayers-ai/memory/commit/bfed808581a7d26f80e5517c525dff81b8feb301))
* note matching memories before a tool call runs ([#590](https://github.com/fayers-ai/memory/issues/590)) ([5765d47](https://github.com/fayers-ai/memory/commit/5765d474af5670dcdbe42ef6bd1b3960c2251b68))
* surface memories matching each tool call's input ([#509](https://github.com/fayers-ai/memory/issues/509)) ([7c9dce7](https://github.com/fayers-ai/memory/commit/7c9dce75b19060892e42524252ceee834c18e8e2))

#### ids

* tell callers to use create_entities when an entity is not found ([#542](https://github.com/fayers-ai/memory/issues/542)) ([a6f06d6](https://github.com/fayers-ai/memory/commit/a6f06d6c0bf11666bcd2c5a5c9107cab010d450a))

#### search

* embed new and changed entities before a semantic search ([#513](https://github.com/fayers-ai/memory/issues/513)) ([f1528c3](https://github.com/fayers-ai/memory/commit/f1528c306c4dccd46632454da64796de2550a8af))

#### server

* report near-duplicate observations in add_observations ([#514](https://github.com/fayers-ai/memory/issues/514)) ([134d210](https://github.com/fayers-ai/memory/commit/134d210d86827a6437372f326f7ced471adba125))

#### surface

* add close semantic matches to action-time surfacing ([#515](https://github.com/fayers-ai/memory/issues/515)) ([724734c](https://github.com/fayers-ai/memory/commit/724734c8f819f925c54333240c47303366cecd88))


### Bug Fixes

* see codemode memory writes made through the namespace form ([#608](https://github.com/fayers-ai/memory/issues/608)) ([6e52791](https://github.com/fayers-ai/memory/commit/6e52791decd32db017a3f14d7e7a32854dfb4709))

#### dream

* retry without --bare when managed settings require a login ([#611](https://github.com/fayers-ai/memory/issues/611)) ([c051438](https://github.com/fayers-ai/memory/commit/c05143844bbe9ef6fa4a0685362ae6a11137aa5c))

#### hooks

* check every entity in a batch add_observations call ([#560](https://github.com/fayers-ai/memory/issues/560)) ([f73b519](https://github.com/fayers-ai/memory/commit/f73b5198f8171aca354ba062b449320e473b1e13))
* clear the memory block after a codemode memory write ([#558](https://github.com/fayers-ai/memory/issues/558)) ([cd3b625](https://github.com/fayers-ai/memory/commit/cd3b625dc244d1fb7bd17cb9685f0f17552eec06))
* ignore string literals when a codemode trigger matches the script's calls ([#585](https://github.com/fayers-ai/memory/issues/585)) ([6fabddc](https://github.com/fayers-ai/memory/commit/6fabddcc7efc9e55340cd922198df7ca216bf86b))
* leave out entities whose observations were shown earlier ([#587](https://github.com/fayers-ai/memory/issues/587)) ([152c790](https://github.com/fayers-ai/memory/commit/152c790702577959bdd52d091143b01cfca2a7c7))
* match untooled pattern triggers only against commands ([#586](https://github.com/fayers-ai/memory/issues/586)) ([669e677](https://github.com/fayers-ai/memory/commit/669e677696a127f42324a82ae00bbf5e55973db9))
* name the read call arguments in the relevant memory note ([#536](https://github.com/fayers-ai/memory/issues/536)) ([88d6670](https://github.com/fayers-ai/memory/commit/88d66700ea3ad801a6deffe919597679d52b7efb))
* stop the wrong-scope guard blocking valid cross-project writes ([#522](https://github.com/fayers-ai/memory/issues/522)) ([5771297](https://github.com/fayers-ai/memory/commit/5771297d73d3793b14e1c2884c7ec3d280820aad))
* use the heavy dream setting when the server is unreachable ([#529](https://github.com/fayers-ai/memory/issues/529)) ([9a9d809](https://github.com/fayers-ai/memory/commit/9a9d8094fa4d9327faa721933d55cd23912edf29))

#### relations

* create a missing project root a relation targets ([#511](https://github.com/fayers-ai/memory/issues/511)) ([c6fcd56](https://github.com/fayers-ai/memory/commit/c6fcd56db09884a23d1549dfb90bcbd3d495e258))

#### rules

* skip the MCP reload ask where pi reconnects the server ([#553](https://github.com/fayers-ai/memory/issues/553)) ([bb8c8ca](https://github.com/fayers-ai/memory/commit/bb8c8ca9c808c6389a875758adab33b19dd2db01))

#### schema

* list the valid entity types in the create_entities schema ([#520](https://github.com/fayers-ai/memory/issues/520)) ([69d50f7](https://github.com/fayers-ai/memory/commit/69d50f7d3c9ea46a17e1e3c5fcda0eaa6a1919d5))

#### semantic

* embed in small batches without the ONNX memory arena ([#534](https://github.com/fayers-ai/memory/issues/534)) ([cc53b3e](https://github.com/fayers-ai/memory/commit/cc53b3e2d5918ea389088fcea0386d01fd62f322))
* let only one embedder run on a database at a time ([#530](https://github.com/fayers-ai/memory/issues/530)) ([ba5fd69](https://github.com/fayers-ai/memory/commit/ba5fd69c1fb6df7627c61f2aec0c97065d0a5636))

#### server

* fold the task link rule into the create_entities name forms ([#564](https://github.com/fayers-ai/memory/issues/564)) ([760ed10](https://github.com/fayers-ai/memory/commit/760ed10ed5e2b58dcb9f5dcef52ce5b48c730ca7))
* name the right entity-name argument in unknown-field errors ([#552](https://github.com/fayers-ai/memory/issues/552)) ([9cd927c](https://github.com/fayers-ai/memory/commit/9cd927c8e2427a669c5e57e08051d9d918eebdc4))
* reject a task or feature without its required link ([#613](https://github.com/fayers-ai/memory/issues/613)) ([083327c](https://github.com/fayers-ai/memory/commit/083327cbc477df8ae6f0ef227789b30891085a5d))
* say a top-level provenance goes on each entity ([#566](https://github.com/fayers-ai/memory/issues/566)) ([3630ee8](https://github.com/fayers-ai/memory/commit/3630ee8595e61c9b1ccc77fd980c29e3ce04e5b5))
* say entity location must be absolute or start with ~ ([#572](https://github.com/fayers-ai/memory/issues/572)) ([59755db](https://github.com/fayers-ai/memory/commit/59755db8e8f6781367f07cdd0d9656bb8040f1f6))
* shorten the create_entities location wording ([#575](https://github.com/fayers-ai/memory/issues/575)) ([2005b36](https://github.com/fayers-ai/memory/commit/2005b36bdd61733a3cbfc595127e7811f5b3b551))
* tell agents to link a task to a feature, not the project ([#561](https://github.com/fayers-ai/memory/issues/561)) ([ae6782a](https://github.com/fayers-ai/memory/commit/ae6782ad3a97765a4c6c79cd1187eff272aaa643))

#### surface

* show the observations that match the message (+2 more) ([#526](https://github.com/fayers-ai/memory/issues/526)) ([862130b](https://github.com/fayers-ai/memory/commit/862130b77ee18be44125386e156e435473e12090))

#### tracker

* ignore context state fields the tracker no longer has ([#518](https://github.com/fayers-ai/memory/issues/518)) ([c6730e7](https://github.com/fayers-ai/memory/commit/c6730e7bd0ac52e0e3c78e98fda477848c0964d8))

#### visualise

* fit the map at the right zoom when it is revealed mid-layout ([#592](https://github.com/fayers-ai/memory/issues/592)) ([3b85660](https://github.com/fayers-ai/memory/commit/3b85660ed8ae47ae13b9b49212c73b9ba391446c))
* keep the legend below the map tools ([#591](https://github.com/fayers-ai/memory/issues/591)) ([cd29357](https://github.com/fayers-ai/memory/commit/cd29357500e11d8b67c6547d5fd9964eeee42b0e))

#### web

* use inspect.iscoroutinefunction instead of the deprecated asyncio one ([#532](https://github.com/fayers-ai/memory/issues/532)) ([fa2a8ba](https://github.com/fayers-ai/memory/commit/fa2a8baf77697a841242a2ea9a49dded36baeabf))


### Performance Improvements

#### search

* cut the latency of semantic search ([#512](https://github.com/fayers-ai/memory/issues/512)) ([239833c](https://github.com/fayers-ai/memory/commit/239833c8459770702dc1e0f795a754b40079e2e3))


### Miscellaneous Chores

#### deps

* update all non-major dependencies ([#537](https://github.com/fayers-ai/memory/issues/537)) ([6f1f4c3](https://github.com/fayers-ai/memory/commit/6f1f4c3c687dfaa171ffa0b3c3564669b23680e2))
* update all non-major dependencies ([#567](https://github.com/fayers-ai/memory/issues/567)) ([df7c5ca](https://github.com/fayers-ai/memory/commit/df7c5ca727fe4ffb338c23dd9fffe5319592fa8f))
* update biome ([#610](https://github.com/fayers-ai/memory/issues/610)) ([8bd1a4e](https://github.com/fayers-ai/memory/commit/8bd1a4e63337dbaceba9207854f0406b23ef3a8e))
* update cline-hooks to 0.15.1 ([#508](https://github.com/fayers-ai/memory/issues/508)) ([a52d19f](https://github.com/fayers-ai/memory/commit/a52d19f72589f088363088de0a19912c93f5fa8a))


### Code Refactoring

#### capture

* remove the server-side turn capture and distill pass ([#516](https://github.com/fayers-ai/memory/issues/516)) ([1b6e8d8](https://github.com/fayers-ai/memory/commit/1b6e8d8b4ec6824c10a06ffbcda8ca80e6c804b7))

## [0.14.0](https://github.com/fayers-ai/memory/compare/v0.13.0...v0.14.0) (2026-12-10)


### Features

#### capture

* queue a pi turn's memory watcher candidates instead of its reply ([#479](https://github.com/fayers-ai/memory/issues/479)) ([cb45154](https://github.com/fayers-ai/memory/commit/cb45154d283028178c75ef71005a598dfe3cc70b))

#### config

* export the old flat keys the settings file still uses ([#453](https://github.com/fayers-ai/memory/issues/453)) ([0554a81](https://github.com/fayers-ai/memory/commit/0554a819e722bf3dab979d7595c1045767296967))

#### delete

* delete a lone task and its feature in one call ([#465](https://github.com/fayers-ai/memory/issues/465)) ([1ae79b7](https://github.com/fayers-ai/memory/commit/1ae79b786c8b811020d6155d4f51e44bfe984bc8))

#### dream

* let the heavy pass resolve open tasks it shows are done ([#456](https://github.com/fayers-ai/memory/issues/456)) ([9cc9af0](https://github.com/fayers-ai/memory/commit/9cc9af038f518ae162b1630283cfff9a64b13ed2))
* run dream passes on a client against a remote server ([#460](https://github.com/fayers-ai/memory/issues/460)) ([07459cf](https://github.com/fayers-ai/memory/commit/07459cfa239103236ef8d92e425f4a9a0c7d0706))
* run the heavy pass sooner, longer and daily in a long idle period ([#455](https://github.com/fayers-ai/memory/issues/455)) ([3151866](https://github.com/fayers-ai/memory/commit/31518666cb357d2b505fd24f0d8e5b106ca5a380))

#### hooks

* let subagents append to memory ([#448](https://github.com/fayers-ai/memory/issues/448)) ([caaceeb](https://github.com/fayers-ai/memory/commit/caaceebf48cb3a43e838ed6893f15d73a8972115))
* show each surfaced entity's status and top observations ([#472](https://github.com/fayers-ai/memory/issues/472)) ([cfaec9b](https://github.com/fayers-ai/memory/commit/cfaec9b42a426f38abad82e96ac2ea2e652d5c8a))


### Bug Fixes

* stop the memory service within seconds of a restart ([#498](https://github.com/fayers-ai/memory/issues/498)) ([135d947](https://github.com/fayers-ai/memory/commit/135d947308772f5b4ddbf12693f26c8e55a45b5d))

#### config

* export old flat keys as values, not schema defaults ([#451](https://github.com/fayers-ai/memory/issues/451)) ([c790a1a](https://github.com/fayers-ai/memory/commit/c790a1a0a16d9758e0cf573552b3a92cfd115dbd))

#### create

* name target_project when a relation target exists in another project ([#467](https://github.com/fayers-ai/memory/issues/467)) ([69aa769](https://github.com/fayers-ai/memory/commit/69aa7699e63c43ebdf6d0caad5e7691d9955c51a))

#### dream

* claim an interactive heavy dream through the server like a client pass ([#463](https://github.com/fayers-ai/memory/issues/463)) ([782e081](https://github.com/fayers-ai/memory/commit/782e0815f4046a3264b5606abeaedd4ebc4f852c))

#### hooks

* cap the entries and layers in each tracker context file (+1 more) ([#504](https://github.com/fayers-ai/memory/issues/504)) ([797b362](https://github.com/fayers-ai/memory/commit/797b36240d79f1405ec4ae892b4e0de8568b732a))
* clear recall's seen memories when a session compacts ([#490](https://github.com/fayers-ai/memory/issues/490)) ([bd0c680](https://github.com/fayers-ai/memory/commit/bd0c680434a9db6333e5dac5be6ab4e50fe6e9a7))
* count a codemode script as a memory write only when it calls a write tool ([#500](https://github.com/fayers-ai/memory/issues/500)) ([aca859b](https://github.com/fayers-ai/memory/commit/aca859b6678dfdb0b31f3d4956d6c65d86497cf2))
* count only the tools a codemode script reaches in the write gate ([#502](https://github.com/fayers-ai/memory/issues/502)) ([c491f06](https://github.com/fayers-ai/memory/commit/c491f06b787ea0bad4a85a17572e94fe747c4117))
* keep a wrong-scope block across a context rewind ([#494](https://github.com/fayers-ai/memory/issues/494)) ([c04b77a](https://github.com/fayers-ai/memory/commit/c04b77aa6875eb0fd0071e4ebaef96563e8cec0b))
* keep each session's tracker context in its own file ([#477](https://github.com/fayers-ai/memory/issues/477)) ([384be57](https://github.com/fayers-ai/memory/commit/384be57e8d86394090889af059b38917ba6fa349))
* keep recall's seen memories when a session resumes or compacts ([#486](https://github.com/fayers-ai/memory/issues/486)) ([c4b69f5](https://github.com/fayers-ai/memory/commit/c4b69f5e41bacd223d56694f38ec2deb4725ca05))
* let a repeated wrong-scope memory write through without a note ([#487](https://github.com/fayers-ai/memory/issues/487)) ([4c46a41](https://github.com/fayers-ai/memory/commit/4c46a41e5c7fd4a3da7f2cb54fe4dc3f63d212c3))
* match a codemode trigger with a tool only against the script's tool calls ([#481](https://github.com/fayers-ai/memory/issues/481)) ([a8f56aa](https://github.com/fayers-ai/memory/commit/a8f56aa7862541a02e5659f7a156cf17a80af66a))
* pair memory watcher candidates with their own turn's prompt ([#505](https://github.com/fayers-ai/memory/issues/505)) ([cfd5b81](https://github.com/fayers-ai/memory/commit/cfd5b81c585fe09d95b0803d7c66ad03dafcf7d1))
* prune tracker state of sessions idle past the state TTL ([#476](https://github.com/fayers-ai/memory/issues/476)) ([2ec34e2](https://github.com/fayers-ai/memory/commit/2ec34e2a4ce2336cc454940dfac62f685811f4d3))
* read the context window and turn without the write lock on a deduped read ([#470](https://github.com/fayers-ai/memory/issues/470)) ([31dead6](https://github.com/fayers-ai/memory/commit/31dead6d2acf838c96f7b6fff2972c18be8096a6))

#### memory

* delete a task with its own implements and depends-on relations ([#454](https://github.com/fayers-ai/memory/issues/454)) ([feab8eb](https://github.com/fayers-ai/memory/commit/feab8ebbafbccb20d0b774631aa7dc5bf56d6a3c))

#### server

* keep the caller's project root and name the closest entity type ([#492](https://github.com/fayers-ai/memory/issues/492)) ([06ac995](https://github.com/fayers-ai/memory/commit/06ac995f3511b6ffe6e2387db8c353a9a94d2fbe))
* keep the validation error when add_observations gets null observations ([#444](https://github.com/fayers-ai/memory/issues/444)) ([e16dd95](https://github.com/fayers-ai/memory/commit/e16dd9500fe289a3fbf74e784c57a4197837378c))

#### storage

* set a new entity's updated_at to its created_at ([#496](https://github.com/fayers-ai/memory/issues/496)) ([fd04f2c](https://github.com/fayers-ai/memory/commit/fd04f2cd14c9c73d6cda08b798ca12769e19a3ef))


### Performance Improvements

#### hooks

* update the tracker context once per user prompt ([#474](https://github.com/fayers-ai/memory/issues/474)) ([1effb39](https://github.com/fayers-ai/memory/commit/1effb3905b22f0c1aff51c5e1a70c6f74477af8d))

#### tests

* copy a migrated template database instead of migrating per test ([#442](https://github.com/fayers-ai/memory/issues/442)) ([2f88324](https://github.com/fayers-ai/memory/commit/2f8832479e1f763c0a0ce90721bf3548ec8d96fb))


### Miscellaneous Chores

#### deps

* update all non-major dependencies ([#464](https://github.com/fayers-ai/memory/issues/464)) ([5ef1ba6](https://github.com/fayers-ai/memory/commit/5ef1ba65a4429b15103551f50c6cbb864b67b139))

## [0.13.0](https://github.com/fayers-ai/memory/compare/v0.12.1...v0.13.0) (2026-12-07)


### Features

#### cli

* tidy the command list ([#423](https://github.com/fayers-ai/memory/issues/423)) ([fb2100f](https://github.com/fayers-ai/memory/commit/fb2100f3b5bcdd332d49c759b54e86b04fd34c65))

#### config

* group settings into tables ([#432](https://github.com/fayers-ai/memory/issues/432)) ([58f7179](https://github.com/fayers-ai/memory/commit/58f717997187799c53039396a91c64875b3e4b8c))


### Bug Fixes

#### hooks

* keep a home-dir session's scope from following nested repo reads ([#437](https://github.com/fayers-ai/memory/issues/437)) ([b18e90b](https://github.com/fayers-ai/memory/commit/b18e90bfebed86e36bc0d2dfcec757fd954fd46c))
* keep the session scope when a tool runs in a repo outside the workspace ([#430](https://github.com/fayers-ai/memory/issues/430)) ([07af1f9](https://github.com/fayers-ai/memory/commit/07af1f992c02ff44face5e949dfebbb13abb104d))

#### memory

* point a missing entity name to search_nodes ([#427](https://github.com/fayers-ai/memory/issues/427)) ([8ed4dcf](https://github.com/fayers-ai/memory/commit/8ed4dcfee732a9634ecc83ad042abdbc715a3cbf))
* say restore_observations and delete_observations need observations or observationHashes ([#436](https://github.com/fayers-ai/memory/issues/436)) ([d9a835a](https://github.com/fayers-ai/memory/commit/d9a835a76618b21de31543ae8d32e4ce2529e25b))

#### server

* name the per-entity shape when add_observations gets a batched list ([#438](https://github.com/fayers-ai/memory/issues/438)) ([283240f](https://github.com/fayers-ai/memory/commit/283240f69be591ba00eaa148fd0cba71ad8c1f2b))
* reject unknown tool arguments and show the relation shape for every type ([#421](https://github.com/fayers-ai/memory/issues/421)) ([466fc2b](https://github.com/fayers-ai/memory/commit/466fc2b53f820ba3d337cfcd3eae0a292b95f3e2))

#### visualise

* keep the zoom after the user's own vote ([#428](https://github.com/fayers-ai/memory/issues/428)) ([25fba86](https://github.com/fayers-ai/memory/commit/25fba863778ca654c8165e4d0a47034c23851c3b))


### Performance Improvements

#### just

* run tests in parallel and drop coverage from the local run ([#429](https://github.com/fayers-ai/memory/issues/429)) ([cb27f31](https://github.com/fayers-ai/memory/commit/cb27f3127ecd154a828f5b82a436f1b7c3525a46))


### Miscellaneous Chores

#### deps

* lock file maintenance ([#425](https://github.com/fayers-ai/memory/issues/425)) ([269d762](https://github.com/fayers-ai/memory/commit/269d7628686be501da32d722805711d5ff0e0592))

#### just

* let an existing file grow to 10% over the file-length limit ([#435](https://github.com/fayers-ai/memory/issues/435)) ([0425642](https://github.com/fayers-ai/memory/commit/042564293d2ce18aeca48059a88f5e8606c20dca))
* skip linguist-generated files in the file-length check ([#431](https://github.com/fayers-ai/memory/issues/431)) ([aa952cc](https://github.com/fayers-ai/memory/commit/aa952cc16d9e075c8d8040a2fadbe3873c2e26ec))
* skip test files in the file-length check ([#433](https://github.com/fayers-ai/memory/issues/433)) ([904bd66](https://github.com/fayers-ai/memory/commit/904bd6629122645f0f9f7e3038f835c265ff2008))

## [0.12.1](https://github.com/fayers-ai/memory/compare/v0.12.0...v0.12.1) (2026-12-06)


### Bug Fixes

#### cli

* report a failed sudo step in setup-service without a traceback ([#417](https://github.com/fayers-ai/memory/issues/417)) ([12f99e4](https://github.com/fayers-ai/memory/commit/12f99e45584ecdd9f229e9cca874434cee1992ab))

## [0.12.0](https://github.com/fayers-ai/memory/compare/v0.11.0...v0.12.0) (2026-12-06)


### Features

#### eval

* fail PRs whose ranking changes drop BEIR nDCG@10 ([#395](https://github.com/fayers-ai/memory/issues/395)) ([66cc646](https://github.com/fayers-ai/memory/commit/66cc646c95efc777ba6ea396b370eeeb6c93de4c))
* gate the fused bm25+embedding ranking with cached embeddings ([#412](https://github.com/fayers-ai/memory/issues/412)) ([a183d5d](https://github.com/fayers-ai/memory/commit/a183d5d76e0d267034bd88effb969324aababce3))

#### search

* weight name and observation matches above entity type and project matches ([#375](https://github.com/fayers-ai/memory/issues/375)) ([2efba8f](https://github.com/fayers-ai/memory/commit/2efba8fdab50d32f5faac362eb947df64a15dfcb))

#### semantic

* re-embed entities whose text changed ([#407](https://github.com/fayers-ai/memory/issues/407)) ([41efb24](https://github.com/fayers-ai/memory/commit/41efb240400d924776daf981271e1e687fb109d1))

#### visualise

* render the panels with Preact ([#399](https://github.com/fayers-ai/memory/issues/399)) ([0cbc798](https://github.com/fayers-ai/memory/commit/0cbc79865eba6df844a025f5957ebd165fe977ec))
* run the force layouts in a Web Worker ([#400](https://github.com/fayers-ai/memory/issues/400)) ([730fdc3](https://github.com/fayers-ai/memory/commit/730fdc3f19645af4567c05cc137250d8e5607e22))


### Bug Fixes

#### cli

* probe the local server and check every service stop in migrate-db ([#415](https://github.com/fayers-ai/memory/issues/415)) ([ed09ab5](https://github.com/fayers-ai/memory/commit/ed09ab5fee7e3be8db78f3fb520083131b4a06db))
* stop migrate-db when the service stop fails or a server still runs ([#414](https://github.com/fayers-ai/memory/issues/414)) ([582d8aa](https://github.com/fayers-ai/memory/commit/582d8aa5f092bc208ce23439779c97c9c4ac7477))

#### search

* scan the FTS index first on older SQLite ([#409](https://github.com/fayers-ai/memory/issues/409)) ([f32e35d](https://github.com/fayers-ai/memory/commit/f32e35d56a0cbe39f46619bf924faba1a0c889e2))

#### server

* show the inline relation shape in the task link hint ([#413](https://github.com/fayers-ai/memory/issues/413)) ([aa8f04f](https://github.com/fayers-ai/memory/commit/aa8f04f7120084751066bba7a3a5e0f8d73850db))

## [0.11.0](https://github.com/fayers-ai/memory/compare/v0.10.0...v0.11.0) (2026-12-05)


### ⚠ BREAKING CHANGES

* **relations:** link entities across project scopes ([#374](https://github.com/fayers-ai/memory/issues/374))
* **dream:** ask about stale planned tasks instead of archiving them ([#371](https://github.com/fayers-ai/memory/issues/371))
* remove the old-path fallbacks ([#366](https://github.com/fayers-ai/memory/issues/366))

### Features

* let entities link to issues and PRs ([#372](https://github.com/fayers-ai/memory/issues/372)) ([fd775df](https://github.com/fayers-ai/memory/commit/fd775dfac259d268249957f83d161ae2b389bda8))

#### capture

* distill queued turns into observations in an idle dream tier ([#387](https://github.com/fayers-ai/memory/issues/387)) ([9a3a61d](https://github.com/fayers-ai/memory/commit/9a3a61df89d5cf19b80d3ca3206d49961a56fa56))
* queue finished conversation turns on the server ([#383](https://github.com/fayers-ai/memory/issues/383)) ([ac4391a](https://github.com/fayers-ai/memory/commit/ac4391a4230a26d825cf84a87d6a51dedd0c2cd0))
* send each finished turn to the capture queue from the Stop hook ([#385](https://github.com/fayers-ai/memory/issues/385)) ([5ac4375](https://github.com/fayers-ai/memory/commit/5ac4375729e47ee767a1934fbe377234f5feef5e))

#### dream

* ask about stale planned tasks instead of archiving them ([#371](https://github.com/fayers-ai/memory/issues/371)) ([932bff8](https://github.com/fayers-ai/memory/commit/932bff80648998239e8de77a2499616929fc8eeb))
* run a heavy dream on a terminal as an interactive agent session ([#362](https://github.com/fayers-ai/memory/issues/362)) ([da4e005](https://github.com/fayers-ai/memory/commit/da4e0050e4a7520cd6d2fb0e5aedf3eb43f2a757))

#### eval

* compare bm25 column weights on public BEIR datasets ([#382](https://github.com/fayers-ai/memory/issues/382)) ([9449e69](https://github.com/fayers-ai/memory/commit/9449e6986eb63c8f0e49b74491618d04bbd03a56))
* take ranker specs and report search latency in the BEIR bench ([#388](https://github.com/fayers-ai/memory/issues/388)) ([da82f41](https://github.com/fayers-ai/memory/commit/da82f41754bbf8e1c09ba7d1a6673d9d360821d7))

#### hooks

* note when a tool call's path belongs to another registered project ([#378](https://github.com/fayers-ai/memory/issues/378)) ([81c8ac7](https://github.com/fayers-ai/memory/commit/81c8ac7200a99ef4417e44c5d41bd52bf463d745))

#### relations

* link entities across project scopes ([#374](https://github.com/fayers-ai/memory/issues/374)) ([436f066](https://github.com/fayers-ai/memory/commit/436f06652d55fd0224790512a3dcc92877440254))

#### search

* decay entities that name a path, URL, flag or env var faster ([#373](https://github.com/fayers-ai/memory/issues/373)) ([d27b9e5](https://github.com/fayers-ai/memory/commit/d27b9e5d23703e3e826556f3067f4f955a20c392))

#### semantic

* blend dense ranking into search ([#392](https://github.com/fayers-ai/memory/issues/392)) ([255997b](https://github.com/fayers-ai/memory/commit/255997beeff4d1ffa2f73d86251ac5cb111dcd50))
* embed entities locally and add a dense bench ranker ([#391](https://github.com/fayers-ai/memory/issues/391)) ([f91d92d](https://github.com/fayers-ai/memory/commit/f91d92dd5c2e777656e0d672f93de8f05c8d01b8))

#### startup

* list next task links and skip waiting links in the stale review ([#377](https://github.com/fayers-ai/memory/issues/377)) ([ef89843](https://github.com/fayers-ai/memory/commit/ef898439be82dc3914b126d7f96f2340b43ffd11))

#### visualise

* bundle d3 from npm ([#396](https://github.com/fayers-ai/memory/issues/396)) ([6eba772](https://github.com/fayers-ai/memory/commit/6eba7726b63c8a3a365cb3b35e703c79bc932ccb))
* redesign the page around search, facets and an ego graph ([#376](https://github.com/fayers-ai/memory/issues/376)) ([bdf1a87](https://github.com/fayers-ai/memory/commit/bdf1a8768f9fd7737d9081e84d31073c5e63010c))


### Bug Fixes

#### cli

* stop restart waiting on a sudo password prompt ([#361](https://github.com/fayers-ai/memory/issues/361)) ([993c261](https://github.com/fayers-ai/memory/commit/993c261d4b337cb3ce90c79bc560f3150613c5b3))

#### dream

* ask before changing memory and handle bad release tokens and old servers ([#367](https://github.com/fayers-ai/memory/issues/367)) ([0115ece](https://github.com/fayers-ai/memory/commit/0115ece0fb02fc8ffcfc30891a4e458ad5ea3417))
* keep spawn metric keys required ([#403](https://github.com/fayers-ai/memory/issues/403)) ([8330bac](https://github.com/fayers-ai/memory/commit/8330bacdde59dd0d5f606a7644c716afa87f7341))

#### visualise

* keep the search icon clear of the placeholder ([#394](https://github.com/fayers-ai/memory/issues/394)) ([c858796](https://github.com/fayers-ai/memory/commit/c85879670660268d1fe34a4d4dfd172d530c8636))
* lay out the map unseen so its zoom stops jumping on load ([#393](https://github.com/fayers-ai/memory/issues/393)) ([c6141e8](https://github.com/fayers-ai/memory/commit/c6141e895fcbce72c78b289973c9bde27ac5d035))


### Performance Improvements

#### just

* run checks at low priority ([#380](https://github.com/fayers-ai/memory/issues/380)) ([41ebcf0](https://github.com/fayers-ai/memory/commit/41ebcf0a3abaa4b7ab1d2c27d0a778c2551aa67f))


### Miscellaneous Chores

* add biome lint, ascii-code and file-length checks ([#404](https://github.com/fayers-ai/memory/issues/404)) ([58659bc](https://github.com/fayers-ai/memory/commit/58659bcef9f4b3e170e0a3e8ccada578463690ad))
* add dead-code, duplicate, complexity and unused-code checks ([#402](https://github.com/fayers-ai/memory/issues/402)) ([46a3b2f](https://github.com/fayers-ai/memory/commit/46a3b2fe5f38cc4937ec6c0a7284478149babc83))

#### deps

* update all non-major dependencies ([#386](https://github.com/fayers-ai/memory/issues/386)) ([805e2cf](https://github.com/fayers-ai/memory/commit/805e2cf4996fb79905549ecef585b084c14d29c4))


### Code Refactoring

* remove the old-path fallbacks ([#366](https://github.com/fayers-ai/memory/issues/366)) ([3df36d9](https://github.com/fayers-ai/memory/commit/3df36d9ecfe9dd3aab9971bfcc6e794488020a8f))

## [0.10.0](https://github.com/fayers-ai/memory/compare/v0.9.1...v0.10.0) (2026-12-04)


### Features

#### config

* export the config file and settings schema to llm-prompts ([#360](https://github.com/fayers-ai/memory/issues/360)) ([24c55df](https://github.com/fayers-ai/memory/commit/24c55df33fb8c05f40356ee5a4c0dbe07f889641))

#### dream

* follow a command line dream's agent session until it ends ([#358](https://github.com/fayers-ai/memory/issues/358)) ([fb54f5f](https://github.com/fayers-ai/memory/commit/fb54f5fee52c7c95cbacd64c6d0d1c9c8aea8c29))
* resolve done tasks and archive stale planned tasks in heavy dreams ([#359](https://github.com/fayers-ai/memory/issues/359)) ([cfe237f](https://github.com/fayers-ai/memory/commit/cfe237f858b03b8158189bf7f642d3b650b9483e))

#### rules

* record a task's goal and why when it is created ([#330](https://github.com/fayers-ai/memory/issues/330)) ([029c4d3](https://github.com/fayers-ai/memory/commit/029c4d3ae73d33bbd4491df1b6029439d59b3b91))


### Bug Fixes

* reset the stop gate only on a real user prompt ([#327](https://github.com/fayers-ai/memory/issues/327)) ([921f75e](https://github.com/fayers-ai/memory/commit/921f75e780fe6fe31ff0c24adaa93fca20bff0af))

#### ci

* pass the org app secrets to the dependencies workflow ([#339](https://github.com/fayers-ai/memory/issues/339)) ([76dde49](https://github.com/fayers-ai/memory/commit/76dde49b5e59338d3465cc2aeae42facca77ae08))

#### hooks

* count a pi reader fork as narrow work ([#350](https://github.com/fayers-ai/memory/issues/350)) ([80fc4b0](https://github.com/fayers-ai/memory/commit/80fc4b00e72735fab2d4d9f1d585e43a7edfc35e))


### Performance Improvements

#### server

* gzip HTTP responses ([#347](https://github.com/fayers-ai/memory/issues/347)) ([218c639](https://github.com/fayers-ai/memory/commit/218c6399163904fb5f5c64025795a7d68e654695))


### Miscellaneous Chores

#### deps

* lock file maintenance ([#293](https://github.com/fayers-ai/memory/issues/293)) ([1b7d323](https://github.com/fayers-ai/memory/commit/1b7d32314f73afb6ad19431354a21c92ed8fd6b9))

## [0.9.1](https://github.com/fayers-ai/memory/compare/v0.9.0...v0.9.1) (2026-12-02)


### Bug Fixes

#### ci

* pass the org app secrets to release dispatch ([#336](https://github.com/fayers-ai/memory/issues/336)) ([0189e08](https://github.com/fayers-ai/memory/commit/0189e083d6c1e1af1f337acf28437bb38ed793e1))


### Miscellaneous Chores

* stop passing PROJECTS_TOKEN to the dependencies workflow ([#328](https://github.com/fayers-ai/memory/issues/328)) ([8b7d6b0](https://github.com/fayers-ai/memory/commit/8b7d6b0fbf8034d9867e2ef4ff6feb39d78ea896))
* sync shared files from ci ([#326](https://github.com/fayers-ai/memory/issues/326)) ([befa62c](https://github.com/fayers-ai/memory/commit/befa62cba8118df1c54f838be632a831d2117aab))
* sync shared files from ci ([#331](https://github.com/fayers-ai/memory/issues/331)) ([0040249](https://github.com/fayers-ai/memory/commit/004024914e280c58c9edf1a3991014528c9953ba))
* sync shared files from ci ([#334](https://github.com/fayers-ai/memory/issues/334)) ([1dc9fec](https://github.com/fayers-ai/memory/commit/1dc9fec2ad704dbda782e000408ccb0aa3b5b524))
* sync shared files from ci ([#337](https://github.com/fayers-ai/memory/issues/337)) ([e9a16fb](https://github.com/fayers-ai/memory/commit/e9a16fb5ea3f9b211c6c391c777c0aafb46097a3))
* sync shared files from llm-prompts-ci ([#323](https://github.com/fayers-ai/memory/issues/323)) ([12713c3](https://github.com/fayers-ai/memory/commit/12713c306c946f9107dbfd402cf9ca9cb82c5856))

## [0.9.0](https://github.com/alexfayers/mcp-memory/compare/v0.8.0...v0.9.0) (2026-12-01)


### ⚠ BREAKING CHANGES

* **cli:** build server and API URLs from one helper ([#311](https://github.com/alexfayers/mcp-memory/issues/311))

### Features

* move settings to a config file ([#305](https://github.com/alexfayers/mcp-memory/issues/305)) ([e75e42f](https://github.com/alexfayers/mcp-memory/commit/e75e42fd369d07ecc0c00bb749d3fb7db843c931))


### Bug Fixes

* read and write every agent config with one JSONC reader and atomic writer ([#313](https://github.com/alexfayers/mcp-memory/issues/313)) ([9a807da](https://github.com/alexfayers/mcp-memory/commit/9a807dac9802255776917ea31d749f1f94c9b16a))

#### cli

* build server and API URLs from one helper ([#311](https://github.com/alexfayers/mcp-memory/issues/311)) ([40c913a](https://github.com/alexfayers/mcp-memory/commit/40c913af254b44673a9279ffacfeaeee2863adf7))


### Miscellaneous Chores

* sync shared files from llm-prompts-ci ([#303](https://github.com/alexfayers/mcp-memory/issues/303)) ([2912af2](https://github.com/alexfayers/mcp-memory/commit/2912af25821811ca22afd2d291e3d33489323284))
* sync shared files from llm-prompts-ci ([#306](https://github.com/alexfayers/mcp-memory/issues/306)) ([0296bd1](https://github.com/alexfayers/mcp-memory/commit/0296bd183f7ff063c9b2379a0f6551678445b584))
* sync shared files from llm-prompts-ci ([#316](https://github.com/alexfayers/mcp-memory/issues/316)) ([f80eb2d](https://github.com/alexfayers/mcp-memory/commit/f80eb2d8ff995833655a95e47b31c53812670071))
* sync shared files from llm-prompts-ci ([#317](https://github.com/alexfayers/mcp-memory/issues/317)) ([a162bb2](https://github.com/alexfayers/mcp-memory/commit/a162bb222f0ec9d2221bf29bc537f9267e72160d))
* sync shared files from llm-prompts-ci ([#318](https://github.com/alexfayers/mcp-memory/issues/318)) ([736c768](https://github.com/alexfayers/mcp-memory/commit/736c768843c95809ab8915b40e11a22efe2b5558))
* sync shared files from llm-prompts-ci ([#319](https://github.com/alexfayers/mcp-memory/issues/319)) ([91391a8](https://github.com/alexfayers/mcp-memory/commit/91391a826d7d72504c5929601051f7c7d2fd3df3))
* sync shared files from llm-prompts-ci ([#321](https://github.com/alexfayers/mcp-memory/issues/321)) ([77beb29](https://github.com/alexfayers/mcp-memory/commit/77beb29f840853c2553e2db2f280748ef6ac7ef3))
* sync shared files from llm-prompts-ci ([#322](https://github.com/alexfayers/mcp-memory/issues/322)) ([79c9d9a](https://github.com/alexfayers/mcp-memory/commit/79c9d9a9c4ea6840d9098c63c107b27e2c5fa84d))

## [0.8.0](https://github.com/alexfayers/mcp-memory/compare/v0.7.1...v0.8.0) (2026-11-30)


### Features

* **dream:** report token, turn and cost usage per pass ([#271](https://github.com/alexfayers/mcp-memory/issues/271)) ([17ea582](https://github.com/alexfayers/mcp-memory/commit/17ea582b0236f53a3187c3951daa16675bbd6edd))
* **rules:** surface memory conflicts to the user ([#272](https://github.com/alexfayers/mcp-memory/issues/272)) ([1329278](https://github.com/alexfayers/mcp-memory/commit/1329278e5781c2bef45d5cd16fe059c7d5c5935f))


### Bug Fixes

* **prompts:** trim tool descriptions ([#274](https://github.com/alexfayers/mcp-memory/issues/274)) ([e303700](https://github.com/alexfayers/mcp-memory/commit/e30370034e9875ce61a4c5e25300112232040f60))
* **telemetry:** drop the module parameter from the send contract ([#288](https://github.com/alexfayers/mcp-memory/issues/288)) ([c0b443d](https://github.com/alexfayers/mcp-memory/commit/c0b443d162fe1377701ccc1d6190f1a1e8767dbb))


### Miscellaneous Chores

* **deps:** lock file maintenance ([#289](https://github.com/alexfayers/mcp-memory/issues/289)) ([8cd340a](https://github.com/alexfayers/mcp-memory/commit/8cd340ad1a54d7abbcb2c2d9fc6889b094650fcc))
* **deps:** lock file maintenance ([#291](https://github.com/alexfayers/mcp-memory/issues/291)) ([ef21096](https://github.com/alexfayers/mcp-memory/commit/ef21096d2d43a1ada0197c3c688afc560d1d270a))
* sync shared files from llm-prompts-ci ([#277](https://github.com/alexfayers/mcp-memory/issues/277)) ([7f7f471](https://github.com/alexfayers/mcp-memory/commit/7f7f471af594c19b1dbd3bdf42e0e2b0e42c6ccc))
* sync shared files from llm-prompts-ci ([#286](https://github.com/alexfayers/mcp-memory/issues/286)) ([8140ded](https://github.com/alexfayers/mcp-memory/commit/8140dedd53b1314563bbb3444c60eb65e90f9efa))
* sync shared files from llm-prompts-ci ([#287](https://github.com/alexfayers/mcp-memory/issues/287)) ([a073260](https://github.com/alexfayers/mcp-memory/commit/a073260e4c48ba8ff88fc4d8bb4fd6356d4c09c6))
* sync shared files from llm-prompts-ci ([#292](https://github.com/alexfayers/mcp-memory/issues/292)) ([04cfc1a](https://github.com/alexfayers/mcp-memory/commit/04cfc1aee9f9f9a8cc1960c4accb2f9784d61075))
* sync shared files from llm-prompts-ci ([#294](https://github.com/alexfayers/mcp-memory/issues/294)) ([756bed2](https://github.com/alexfayers/mcp-memory/commit/756bed219fc2046d895bcca36842d0693dd9a431))
* sync shared files from llm-prompts-ci ([#295](https://github.com/alexfayers/mcp-memory/issues/295)) ([fea2378](https://github.com/alexfayers/mcp-memory/commit/fea237803b40a1898de0a39605861cf3d1b96c54))

## [0.7.1](https://github.com/alexfayers/mcp-memory/compare/v0.7.0...v0.7.1) (2026-11-29)


### Bug Fixes

* **dream:** keep on-disk tier configs when another process writes status ([#270](https://github.com/alexfayers/mcp-memory/issues/270)) ([78e75dd](https://github.com/alexfayers/mcp-memory/commit/78e75dd35e6b6c7e8748fb24341c9b63fe53ba46))

## [0.7.0](https://github.com/alexfayers/mcp-memory/compare/v0.6.0...v0.7.0) (2026-11-28)


### Features

* **audit:** clean up observation labels that repeat their date or provenance ([#251](https://github.com/alexfayers/mcp-memory/issues/251)) ([7e271f4](https://github.com/alexfayers/mcp-memory/commit/7e271f4d528d5e59dddbf5f57b7967aec59670f3))
* **cli:** add a --version flag that prints the installed version ([#266](https://github.com/alexfayers/mcp-memory/issues/266)) ([b669791](https://github.com/alexfayers/mcp-memory/commit/b669791c2cacec9e94e149192011083408c55f31))
* **cli:** add a teardown command that removes the service and the agent config entries ([#248](https://github.com/alexfayers/mcp-memory/issues/248)) ([03f806f](https://github.com/alexfayers/mcp-memory/commit/03f806f5aaca1b91220deb2bfccdcef946325eeb))
* **cli:** let teardown cover opencode and only the chosen agents ([#256](https://github.com/alexfayers/mcp-memory/issues/256)) ([ba4d4ab](https://github.com/alexfayers/mcp-memory/commit/ba4d4abe3b335675dae215cfca4a457f498acda2))
* **cli:** skip the background service when MCP_MEMORY_NO_SERVICE=1 ([#260](https://github.com/alexfayers/mcp-memory/issues/260)) ([663b15b](https://github.com/alexfayers/mcp-memory/commit/663b15b0057926a46cd3dfdc7a9fb75570681a5a))
* **hooks:** block memory writes from subagents ([#249](https://github.com/alexfayers/mcp-memory/issues/249)) ([8c6cf73](https://github.com/alexfayers/mcp-memory/commit/8c6cf73f9b7cc8b0cc8718a0047357924d0c73cf))
* **maintenance:** set retention windows per project scope ([#259](https://github.com/alexfayers/mcp-memory/issues/259)) ([27d22a3](https://github.com/alexfayers/mcp-memory/commit/27d22a3a0fec4071bd52ccf632b717d2fd1e6d33))
* **server:** suggest close entity names and show expected arguments on bad calls ([#264](https://github.com/alexfayers/mcp-memory/issues/264)) ([62aebe8](https://github.com/alexfayers/mcp-memory/commit/62aebe86759dcc59982032be046bab2d826ed47e))
* **storage:** strip redundant date, time and provenance labels on write ([#252](https://github.com/alexfayers/mcp-memory/issues/252)) ([41d272f](https://github.com/alexfayers/mcp-memory/commit/41d272feea760956baf8d4034f9ee0baea4f8fa1))

## [0.6.0](https://github.com/alexfayers/mcp-memory/compare/v0.5.0...v0.6.0) (2026-11-27)


### Features

* **hooks:** drop tracker and recall state once a rewind, /tree or compaction removes its point from the context ([#242](https://github.com/alexfayers/mcp-memory/issues/242)) ([c88b82a](https://github.com/alexfayers/mcp-memory/commit/c88b82a5a1132c55561dfa325834fba4c84e03c3))
* **hooks:** name the memories that strongly match each user message ([#245](https://github.com/alexfayers/mcp-memory/issues/245)) ([a8c07d1](https://github.com/alexfayers/mcp-memory/commit/a8c07d11c5884be9f0bd2c2b58d90688fd3c3a7b))
* **hooks:** recall observations anchored to a commit's patch-id ([#243](https://github.com/alexfayers/mcp-memory/issues/243)) ([7a8022b](https://github.com/alexfayers/mcp-memory/commit/7a8022bf7eeac091143a14b94942818725c0b0c0))
* **hooks:** recall observations from their triggers ([#239](https://github.com/alexfayers/mcp-memory/issues/239)) ([1ce2dc3](https://github.com/alexfayers/mcp-memory/commit/1ce2dc37aec26a405ffbd30951dfbc25f4b2540f))
* keep the database and state files under the shared llm-prompts root ([#237](https://github.com/alexfayers/mcp-memory/issues/237)) ([e19caaf](https://github.com/alexfayers/mcp-memory/commit/e19caaf67ce665a8f6b62f112b2593d560295eb5))
* **rules:** add a recall trigger when recording a do-not-run gotcha ([#244](https://github.com/alexfayers/mcp-memory/issues/244)) ([d864d87](https://github.com/alexfayers/mcp-memory/commit/d864d8759f6f86e21e5fe387c6c390fa12280a9f))
* **rules:** keep dates and provenance prefixes out of observation text ([#246](https://github.com/alexfayers/mcp-memory/issues/246)) ([ea879ef](https://github.com/alexfayers/mcp-memory/commit/ea879ef981923b11ffbbb9c33bc178ade6d85c47))
* **server:** warn when an entity's location belongs to another scope ([#255](https://github.com/alexfayers/mcp-memory/issues/255)) ([55725d7](https://github.com/alexfayers/mcp-memory/commit/55725d7931f1c2ca4f523151f60dc08bcd586a32))
* **visualise:** rebuild the visualiser around a searchable entity list ([#247](https://github.com/alexfayers/mcp-memory/issues/247)) ([43f7aae](https://github.com/alexfayers/mcp-memory/commit/43f7aaeda2ebf3bdee5cf052704309592eabcc55))
* **visualise:** vote from -3 to 3 on the dashboard ([#250](https://github.com/alexfayers/mcp-memory/issues/250)) ([21f5d09](https://github.com/alexfayers/mcp-memory/commit/21f5d09ee7365de58cf31b17d388dee3b9be73ac))


### Bug Fixes

* **ci:** pass the JS test files to node --test by glob ([#253](https://github.com/alexfayers/mcp-memory/issues/253)) ([324d3bf](https://github.com/alexfayers/mcp-memory/commit/324d3bfb1af029da1a20245fb0fe00566d74fd22))

## [0.5.0](https://github.com/alexfayers/mcp-memory/compare/v0.4.0...v0.5.0) (2026-11-26)


### Features

* **observations:** record where each observation came from ([#208](https://github.com/alexfayers/mcp-memory/issues/208)) ([3785a6f](https://github.com/alexfayers/mcp-memory/commit/3785a6f2d554a87ded9e7c7219f966bafce3d449))


### Miscellaneous Chores

* sync shared files from llm-prompts-ci ([#233](https://github.com/alexfayers/mcp-memory/issues/233)) ([0d43838](https://github.com/alexfayers/mcp-memory/commit/0d43838b972ac73c3997d9348902a4c88f3891fd))

## [0.4.0](https://github.com/alexfayers/mcp-memory/compare/v0.3.2...v0.4.0) (2026-11-24)


### Features

* add opencode install target ([#199](https://github.com/alexfayers/mcp-memory/issues/199)) ([6d9e691](https://github.com/alexfayers/mcp-memory/commit/6d9e691a0b347aae4666ad8f0403025b91566e48))
* **dream:** show the dream's progress live while waiting ([#204](https://github.com/alexfayers/mcp-memory/issues/204)) ([e28f2f9](https://github.com/alexfayers/mcp-memory/commit/e28f2f98387e908fcc7261de987a5770e309a9b6))


### Bug Fixes

* **dream:** match model ids by exact family and version (+1 more) ([#207](https://github.com/alexfayers/mcp-memory/issues/207)) ([5f36acc](https://github.com/alexfayers/mcp-memory/commit/5f36accfa8b6de4c1d0a45149ba39065b584a7a0))


### Miscellaneous Chores

* **deps:** update fayers-configs lock source ([#230](https://github.com/alexfayers/mcp-memory/issues/230)) ([b7fef37](https://github.com/alexfayers/mcp-memory/commit/b7fef3737f8730f7adebc5f5c95a70221e1c36ef))
* **deps:** update github actions ([#227](https://github.com/alexfayers/mcp-memory/issues/227)) ([e38ea13](https://github.com/alexfayers/mcp-memory/commit/e38ea133cfdcf86771bbd9309791024b704d8681))

## [0.3.2](https://github.com/alexfayers/mcp-memory/compare/v0.3.1...v0.3.2) (2026-11-23)


### Miscellaneous Chores

* **deps:** lock file maintenance ([#224](https://github.com/alexfayers/mcp-memory/issues/224)) ([35f05b5](https://github.com/alexfayers/mcp-memory/commit/35f05b513ca7ecff95123edbda44161a1a1b48d5))

## [0.3.1](https://github.com/alexfayers/mcp-memory/compare/v0.3.0...v0.3.1) (2026-11-22)


### Miscellaneous Chores

* **deps:** update github actions ([#221](https://github.com/alexfayers/mcp-memory/issues/221)) ([7f2b1aa](https://github.com/alexfayers/mcp-memory/commit/7f2b1aab2958b7b93efbac211f1ebc770c61b277))

## [0.3.0](https://github.com/alexfayers/mcp-memory/compare/v0.2.0...v0.3.0) (2026-11-21)


### Features

* **hooks:** skip the memory-review nudge when the server runs heavy dreaming ([#205](https://github.com/alexfayers/mcp-memory/issues/205)) ([18f61cd](https://github.com/alexfayers/mcp-memory/commit/18f61cd31e1233052f9c3c3736c69ece9858a75a))


### Bug Fixes

* **deps:** lock llm-prompts with the release tag in versions ([#217](https://github.com/alexfayers/mcp-memory/issues/217)) ([3965e0e](https://github.com/alexfayers/mcp-memory/commit/3965e0e76259541b0d506356c9d735ad0260b63a))


### Miscellaneous Chores

* sync shared files from llm-prompts-ci ([#219](https://github.com/alexfayers/mcp-memory/issues/219)) ([9202f89](https://github.com/alexfayers/mcp-memory/commit/9202f89ef376d56cfa37de33d2e8e7a8ef4d3b86))

## [0.2.0](https://github.com/alexfayers/mcp-memory/compare/v0.1.3...v0.2.0) (2026-11-20)


### Features

* **hooks:** require a task at stop only after wide work ([#213](https://github.com/alexfayers/mcp-memory/issues/213)) ([b1e4e91](https://github.com/alexfayers/mcp-memory/commit/b1e4e91915f692de418841889de5e08ca48dc048))

## [0.1.3](https://github.com/alexfayers/mcp-memory/compare/v0.1.2...v0.1.3) (2026-11-19)


### Bug Fixes

* **dream:** fall back to claude when pi cannot find the model (+1 more) ([#203](https://github.com/alexfayers/mcp-memory/issues/203)) ([f1a6cd8](https://github.com/alexfayers/mcp-memory/commit/f1a6cd8c1df7665eaaca6797e6b103980929dd43))


### Miscellaneous Chores

* sync shared files from llm-prompts-ci ([#201](https://github.com/alexfayers/mcp-memory/issues/201)) ([abaf602](https://github.com/alexfayers/mcp-memory/commit/abaf60258f81eb5d5ff7447da1ec5bc14877789a))

## [0.1.2](https://github.com/alexfayers/mcp-memory/compare/v0.1.1...v0.1.2) (2026-11-17)


### Miscellaneous Chores

* sync shared files from llm-prompts-ci ([#196](https://github.com/alexfayers/mcp-memory/issues/196)) ([b87e61c](https://github.com/alexfayers/mcp-memory/commit/b87e61c7382bb2a575f26c6d0901e634928cab46))

## [0.1.1](https://github.com/alexfayers/mcp-memory/compare/v0.1.0...v0.1.1) (2026-11-16)


### Miscellaneous Chores

* **deps:** lock file maintenance ([#194](https://github.com/alexfayers/mcp-memory/issues/194)) ([114db67](https://github.com/alexfayers/mcp-memory/commit/114db6729f695e688b1b514a3748a8137e59c89d))
* sync Copilot review rules from llm-prompts-ci ([#190](https://github.com/alexfayers/mcp-memory/issues/190)) ([b1deb37](https://github.com/alexfayers/mcp-memory/commit/b1deb377fb2b07179b85ad80f472389b6252d92b))
* sync shared files from llm-prompts-ci ([#191](https://github.com/alexfayers/mcp-memory/issues/191)) ([85bfea9](https://github.com/alexfayers/mcp-memory/commit/85bfea9a9caea87904324d5ed99b3ae4edc070cb))
* sync shared files from llm-prompts-ci ([#193](https://github.com/alexfayers/mcp-memory/issues/193)) ([c09119e](https://github.com/alexfayers/mcp-memory/commit/c09119e0211a65cd1fc1e6317875abb237c8a31c))
