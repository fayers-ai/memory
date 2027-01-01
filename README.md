# Repository Coverage

[Full report](https://htmlpreview.github.io/?https://github.com/fayers-ai/memory/blob/python-coverage-comment-action-data/htmlcov/index.html)

| Name                                                  |    Stmts |     Miss |   Cover |   Missing |
|------------------------------------------------------ | -------: | -------: | ------: | --------: |
| conftest.py                                           |       20 |        3 |     85% |14, 16, 27 |
| src/mcp\_memory/\_\_init\_\_.py                       |        0 |        0 |    100% |           |
| src/mcp\_memory/cli.py                                |      799 |       75 |     91% |219, 226-229, 248-253, 293-302, 335, 347, 400-402, 648, 674, 681-682, 697-699, 718-719, 726-727, 731-733, 816-818, 904-905, 929, 1041-1042, 1047-1049, 1076-1077, 1141-1148, 1157-1159, 1206-1207, 1220-1221, 1326, 1328, 1330, 1334-1336, 1392-1394 |
| src/mcp\_memory/commands/\_\_init\_\_.py              |        0 |        0 |    100% |           |
| src/mcp\_memory/commands/client\_pass.py              |       26 |        3 |     88% | 33-34, 42 |
| src/mcp\_memory/commands/frontends.py                 |        6 |        0 |    100% |           |
| src/mcp\_memory/commands/parser.py                    |       75 |        0 |    100% |           |
| src/mcp\_memory/config.py                             |      232 |        4 |     98% |156, 338-339, 473 |
| src/mcp\_memory/curation/\_\_init\_\_.py              |        0 |        0 |    100% |           |
| src/mcp\_memory/curation/audit.py                     |      213 |        1 |     99% |       490 |
| src/mcp\_memory/curation/dream.py                     |      625 |       15 |     98% |249, 367-369, 379-381, 693, 698, 743, 835, 975-976, 1273-1274 |
| src/mcp\_memory/curation/dream\_client.py             |       84 |       14 |     83% |73-76, 78, 82, 88-90, 110-111, 120, 135, 142 |
| src/mcp\_memory/curation/dream\_status.py             |      153 |        2 |     99% |  308, 342 |
| src/mcp\_memory/curation/github\_issues.py            |       36 |        5 |     86% |     45-56 |
| src/mcp\_memory/curation/names/\_\_init\_\_.py        |        0 |        0 |    100% |           |
| src/mcp\_memory/curation/names/projects.py            |       32 |        1 |     97% |        34 |
| src/mcp\_memory/curation/plan\_apply.py               |      191 |        1 |     99% |        74 |
| src/mcp\_memory/db/\_\_init\_\_.py                    |        0 |        0 |    100% |           |
| src/mcp\_memory/db/backup.py                          |      110 |        4 |     96% |   155-158 |
| src/mcp\_memory/db/export\_import.py                  |       76 |        3 |     96% | 53-54, 89 |
| src/mcp\_memory/db/provenance\_backfill.py            |       26 |        0 |    100% |           |
| src/mcp\_memory/db/relocate.py                        |       73 |        3 |     96% | 37-38, 49 |
| src/mcp\_memory/deprecated\_cli.py                    |        5 |        0 |    100% |           |
| src/mcp\_memory/entity\_prefix.py                     |        8 |        0 |    100% |           |
| src/mcp\_memory/hooks/\_\_init\_\_.py                 |        0 |        0 |    100% |           |
| src/mcp\_memory/hooks/memory\_args.py                 |       16 |        0 |    100% |           |
| src/mcp\_memory/hooks/plugin.py                       |      198 |       12 |     94% |167, 224, 227-229, 249, 256-260, 344 |
| src/mcp\_memory/hooks/plugin\_parts/\_\_init\_\_.py   |        0 |        0 |    100% |           |
| src/mcp\_memory/hooks/plugin\_parts/constants.py      |       31 |        0 |    100% |           |
| src/mcp\_memory/hooks/plugin\_parts/frustration.py    |       41 |        8 |     80% |75-76, 81-89 |
| src/mcp\_memory/hooks/plugin\_parts/gates.py          |       97 |        0 |    100% |           |
| src/mcp\_memory/hooks/plugin\_parts/notes.py          |       73 |        1 |     99% |        71 |
| src/mcp\_memory/hooks/plugin\_parts/projects.py       |       52 |        1 |     98% |        98 |
| src/mcp\_memory/hooks/plugin\_parts/tool\_kinds.py    |      129 |        4 |     97% |166, 168, 219-220 |
| src/mcp\_memory/hooks/recall.py                       |      273 |        7 |     97% |128, 146, 213, 233, 238, 303, 386 |
| src/mcp\_memory/hooks/review\_tracker.py              |       33 |        0 |    100% |           |
| src/mcp\_memory/hooks/scope.py                        |       44 |        1 |     98% |        17 |
| src/mcp\_memory/hooks/tracker.py                      |      199 |        0 |    100% |           |
| src/mcp\_memory/hooks/wrapper\_write.py               |       16 |        0 |    100% |           |
| src/mcp\_memory/legacy\_batch.py                      |       24 |        5 |     79% |14, 17, 22, 24, 35 |
| src/mcp\_memory/migrations/\_\_init\_\_.py            |        0 |        0 |    100% |           |
| src/mcp\_memory/migrations/runner.py                  |       32 |        4 |     88% |     24-27 |
| src/mcp\_memory/migrations/schema.py                  |       23 |        0 |    100% |           |
| src/mcp\_memory/models.py                             |      119 |        1 |     99% |       124 |
| src/mcp\_memory/search/\_\_init\_\_.py                |        0 |        0 |    100% |           |
| src/mcp\_memory/search/dedupe.py                      |       35 |        1 |     97% |        45 |
| src/mcp\_memory/search/embedder.py                    |       11 |        2 |     82% |     21-22 |
| src/mcp\_memory/search/near\_duplicates.py            |       49 |        1 |     98% |        87 |
| src/mcp\_memory/search/paging.py                      |       29 |        0 |    100% |           |
| src/mcp\_memory/search/semantic.py                    |      109 |        4 |     96% |55-56, 64, 172 |
| src/mcp\_memory/search/tool\_names.py                 |        5 |        0 |    100% |           |
| src/mcp\_memory/server.py                             |      751 |       26 |     97% |113-114, 140, 561, 571, 613, 626, 735-737, 741, 856-857, 910, 928-929, 1017-1018, 1032-1033, 1256-1257, 1405, 1825-1826, 1887 |
| src/mcp\_memory/settings/\_\_init\_\_.py              |        0 |        0 |    100% |           |
| src/mcp\_memory/settings/legacy.py                    |       55 |        0 |    100% |           |
| src/mcp\_memory/settings/tables.py                    |       44 |        0 |    100% |           |
| src/mcp\_memory/storage/\_\_init\_\_.py               |        5 |        0 |    100% |           |
| src/mcp\_memory/storage/bootstrap.py                  |       37 |        0 |    100% |           |
| src/mcp\_memory/storage/connection.py                 |       69 |        0 |    100% |           |
| src/mcp\_memory/storage/operations/\_\_init\_\_.py    |        0 |        0 |    100% |           |
| src/mcp\_memory/storage/operations/maintenance.py     |       70 |        3 |     96% |271-272, 279 |
| src/mcp\_memory/storage/operations/reads.py           |      178 |        4 |     98% |235, 350, 367-368 |
| src/mcp\_memory/storage/operations/transfer.py        |      133 |        1 |     99% |       233 |
| src/mcp\_memory/storage/pure/\_\_init\_\_.py          |        0 |        0 |    100% |           |
| src/mcp\_memory/storage/pure/ranking.py               |       36 |        0 |    100% |           |
| src/mcp\_memory/storage/pure/rows.py                  |       73 |        4 |     95% |64, 72, 77, 87 |
| src/mcp\_memory/storage/pure/sql.py                   |       22 |        0 |    100% |           |
| src/mcp\_memory/storage/repositories/\_\_init\_\_.py  |        0 |        0 |    100% |           |
| src/mcp\_memory/storage/repositories/entities.py      |      207 |        8 |     96% |60, 65, 134-136, 138, 243, 310 |
| src/mcp\_memory/storage/repositories/observations.py  |      180 |        0 |    100% |           |
| src/mcp\_memory/storage/repositories/projects.py      |      145 |        2 |     99% |  157, 219 |
| src/mcp\_memory/storage/repositories/relations.py     |       89 |        1 |     99% |       159 |
| src/mcp\_memory/storage/repositories/telemetry.py     |       49 |        1 |     98% |        75 |
| src/mcp\_memory/storage/services/\_\_init\_\_.py      |        0 |        0 |    100% |           |
| src/mcp\_memory/storage/services/fts.py               |       11 |        0 |    100% |           |
| src/mcp\_memory/storage/services/ids.py               |       91 |        1 |     99% |       153 |
| src/mcp\_memory/storage/services/integrity.py         |       35 |        0 |    100% |           |
| src/mcp\_memory/storage/services/links.py             |       10 |        0 |    100% |           |
| src/mcp\_memory/storage/services/page/\_\_init\_\_.py |        0 |        0 |    100% |           |
| src/mcp\_memory/storage/services/page/recent.py       |       13 |        0 |    100% |           |
| src/mcp\_memory/storage/services/provenance.py        |        9 |        0 |    100% |           |
| src/mcp\_memory/storage/services/triggers.py          |        9 |        0 |    100% |           |
| src/mcp\_memory/svc/\_\_init\_\_.py                   |        0 |        0 |    100% |           |
| src/mcp\_memory/svc/units.py                          |       10 |        0 |    100% |           |
| src/mcp\_memory/tool\_paths.py                        |       26 |        0 |    100% |           |
| src/mcp\_memory/tool\_schema.py                       |       44 |        1 |     98% |        86 |
| src/mcp\_memory/usage/\_\_init\_\_.py                 |        0 |        0 |    100% |           |
| src/mcp\_memory/usage/eval.py                         |      135 |        0 |    100% |           |
| src/mcp\_memory/usage/metrics.py                      |       86 |        0 |    100% |           |
| src/mcp\_memory/usage/nudge\_count.py                 |       32 |        0 |    100% |           |
| src/mcp\_memory/usage/payload.py                      |       12 |        0 |    100% |           |
| src/mcp\_memory/usage/size/\_\_init\_\_.py            |        0 |        0 |    100% |           |
| src/mcp\_memory/usage/size/bucket.py                  |        6 |        0 |    100% |           |
| src/mcp\_memory/usage/spans/\_\_init\_\_.py           |        2 |        0 |    100% |           |
| src/mcp\_memory/usage/spans/file.py                   |       49 |        3 |     94% |     59-61 |
| src/mcp\_memory/usage/telemetry.py                    |      193 |        6 |     97% |68-69, 149-150, 176-177 |
| src/mcp\_memory/usage/usefulness.py                   |       64 |        3 |     95% |53-54, 117 |
| src/mcp\_memory/usage/version/\_\_init\_\_.py         |        0 |        0 |    100% |           |
| src/mcp\_memory/usage/version/resolved.py             |       14 |        0 |    100% |           |
| src/mcp\_memory/util/\_\_init\_\_.py                  |        0 |        0 |    100% |           |
| src/mcp\_memory/util/activation.py                    |       28 |        8 |     71% |     18-25 |
| src/mcp\_memory/util/atomic\_write.py                 |       35 |        3 |     91% |     34-36 |
| src/mcp\_memory/util/git\_read.py                     |       19 |        1 |     95% |        42 |
| src/mcp\_memory/util/jsonc.py                         |       74 |       11 |     85% |17, 19, 41-46, 62-64 |
| src/mcp\_memory/util/logs.py                          |       18 |        0 |    100% |           |
| src/mcp\_memory/util/path\_resolver.py                |       22 |        1 |     95% |        15 |
| src/mcp\_memory/web/\_\_init\_\_.py                   |        0 |        0 |    100% |           |
| src/mcp\_memory/web/activity.py                       |      113 |        3 |     97% |154-155, 207 |
| src/mcp\_memory/web/api.py                            |      136 |        5 |     96% |83, 216, 249, 253-254 |
| src/mcp\_memory/web/api\_client.py                    |       21 |        3 |     86% | 28, 32-33 |
| src/mcp\_memory/web/dream\_routes.py                  |       51 |        9 |     82% |27-28, 52, 55, 66, 69, 75, 79, 81 |
| src/mcp\_memory/web/visualise.py                      |      226 |        5 |     98% |182, 261-262, 357, 361 |
| tests/\_\_init\_\_.py                                 |       43 |        1 |     98% |        85 |
| tests/cli/\_\_init\_\_.py                             |        0 |        0 |    100% |           |
| tests/cli/test\_command\_names.py                     |       44 |        0 |    100% |           |
| tests/cli/test\_frontends.py                          |       31 |        0 |    100% |           |
| tests/conftest.py                                     |      116 |        4 |     97% |     35-38 |
| tests/eval/\_\_init\_\_.py                            |        0 |        0 |    100% |           |
| tests/eval/badge\_endpoints.py                        |       27 |        1 |     96% |        48 |
| tests/eval/beir\_bench.py                             |      265 |       28 |     89% |112, 279-288, 369-371, 382-394, 398 |
| tests/eval/compare\_baseline.py                       |      206 |        3 |     99% |123, 135, 349 |
| tests/eval/conftest.py                                |       19 |        0 |    100% |           |
| tests/eval/eval\_baseline.py                          |       21 |        0 |    100% |           |
| tests/eval/eval\_fixture.py                           |      255 |        3 |     99% |590-591, 609 |
| tests/eval/eval\_harness.py                           |       72 |        0 |    100% |           |
| tests/eval/latency\_baseline.py                       |       24 |        0 |    100% |           |
| tests/eval/link\_scenarios.py                         |       79 |        0 |    100% |           |
| tests/eval/ranking\_replay.py                         |       25 |        0 |    100% |           |
| tests/eval/regen\_baseline.py                         |       28 |        1 |     96% |        71 |
| tests/eval/size\_baseline.py                          |       45 |        0 |    100% |           |
| tests/eval/surface/\_\_init\_\_.py                    |        0 |        0 |    100% |           |
| tests/eval/surface/bench.py                           |       52 |       52 |      0% |      8-68 |
| tests/eval/test\_badge\_endpoints.py                  |       23 |        0 |    100% |           |
| tests/eval/test\_beir\_bench.py                       |      113 |        1 |     99% |       104 |
| tests/eval/test\_benchmark\_scenarios.py              |       58 |        0 |    100% |           |
| tests/eval/test\_compare\_baseline.py                 |      258 |        0 |    100% |           |
| tests/eval/test\_eval\_baseline.py                    |       26 |        0 |    100% |           |
| tests/eval/test\_eval\_fixture.py                     |      170 |        1 |     99% |       149 |
| tests/eval/test\_eval\_harness.py                     |       96 |        0 |    100% |           |
| tests/eval/test\_latency\_baseline.py                 |       16 |        0 |    100% |           |
| tests/eval/test\_link\_scenarios.py                   |       14 |        0 |    100% |           |
| tests/eval/test\_ranking\_eval.py                     |      403 |        0 |    100% |           |
| tests/eval/test\_ranking\_replay.py                   |       48 |        0 |    100% |           |
| tests/eval/test\_regen\_baseline.py                   |       50 |        0 |    100% |           |
| tests/eval/test\_size\_baseline.py                    |       41 |        0 |    100% |           |
| tests/hooks/\_\_init\_\_.py                           |        0 |        0 |    100% |           |
| tests/hooks/test\_scope\_paths.py                     |       39 |        0 |    100% |           |
| tests/hooks/test\_wrong\_scope.py                     |       52 |        0 |    100% |           |
| tests/marker/\_\_init\_\_.py                          |        0 |        0 |    100% |           |
| tests/marker/test\_platform.py                        |        8 |        0 |    100% |           |
| tests/naming\_check.py                                |      106 |      106 |      0% |    12-163 |
| tests/service/\_\_init\_\_.py                         |        0 |        0 |    100% |           |
| tests/service/test\_activation.py                     |       79 |        0 |    100% |           |
| tests/service/test\_setup\_systemd.py                 |       21 |        0 |    100% |           |
| tests/spans/\_\_init\_\_.py                           |        0 |        0 |    100% |           |
| tests/spans/test\_tool\_spans.py                      |       46 |        0 |    100% |           |
| tests/test\_activity.py                               |      162 |        0 |    100% |           |
| tests/test\_api\_client.py                            |       92 |        0 |    100% |           |
| tests/test\_atomic\_write.py                          |       15 |        1 |     93% |        22 |
| tests/test\_audit.py                                  |      450 |        0 |    100% |           |
| tests/test\_backup.py                                 |      181 |        0 |    100% |           |
| tests/test\_cli.py                                    |     1233 |        1 |     99% |      1754 |
| tests/test\_config.py                                 |      178 |        0 |    100% |           |
| tests/test\_database.py                               |     2273 |        1 |     99% |       685 |
| tests/test\_db\_access.py                             |       13 |        0 |    100% |           |
| tests/test\_docs\_parity.py                           |       23 |        0 |    100% |           |
| tests/test\_dream.py                                  |     1043 |        5 |     99% |573-574, 693, 1263, 1322 |
| tests/test\_dream\_status.py                          |      262 |        0 |    100% |           |
| tests/test\_export\_import.py                         |      369 |        0 |    100% |           |
| tests/test\_git\_read.py                              |       24 |        0 |    100% |           |
| tests/test\_hooks\_plugin.py                          |     1489 |       66 |     96% |1977-1982, 1987-1990, 1995-2003, 2014-2017, 2046-2049, 2091-2094, 2098-2101, 2105-2109, 2113-2115, 2120-2122, 2127-2132, 2136-2137, 2141-2143, 2148-2156 |
| tests/test\_metrics.py                                |      184 |        0 |    100% |           |
| tests/test\_models.py                                 |       13 |        0 |    100% |           |
| tests/test\_nudge\_count.py                           |       12 |        0 |    100% |           |
| tests/test\_path\_resolver.py                         |       43 |        2 |     95% |     57-58 |
| tests/test\_payload.py                                |       69 |        0 |    100% |           |
| tests/test\_plan\_apply.py                            |      361 |        0 |    100% |           |
| tests/test\_provenance\_backfill.py                   |       39 |        0 |    100% |           |
| tests/test\_recall.py                                 |       72 |        0 |    100% |           |
| tests/test\_relocate.py                               |      281 |        0 |    100% |           |
| tests/test\_review\_tracker.py                        |       44 |        0 |    100% |           |
| tests/test\_search\_plan.py                           |       10 |        0 |    100% |           |
| tests/test\_search\_ranking.py                        |        7 |        0 |    100% |           |
| tests/test\_semantic.py                               |      113 |        0 |    100% |           |
| tests/test\_server.py                                 |     1419 |        1 |     99% |      2293 |
| tests/test\_server\_http.py                           |      139 |        0 |    100% |           |
| tests/test\_shared\_tool\_paths.py                    |       66 |        0 |    100% |           |
| tests/test\_telemetry.py                              |      473 |        1 |     99% |       813 |
| tests/test\_telemetry\_contract.py                    |       11 |        0 |    100% |           |
| tests/test\_tool\_annotations.py                      |       18 |        0 |    100% |           |
| tests/test\_tool\_schemas.py                          |      116 |        0 |    100% |           |
| tests/test\_tracker.py                                |      146 |        0 |    100% |           |
| tests/test\_usefulness.py                             |       86 |        0 |    100% |           |
| tests/test\_visualise.py                              |      781 |        2 |     99% |  196, 202 |
| tests/test\_visualise\_browser.py                     |      218 |        4 |     98% |     86-89 |
| tests/tools/\_\_init\_\_.py                           |        0 |        0 |    100% |           |
| tests/tools/test\_descriptions.py                     |        8 |        0 |    100% |           |
| tests/tools/test\_read\_paging.py                     |       97 |        0 |    100% |           |
| tests/util/\_\_init\_\_.py                            |        0 |        0 |    100% |           |
| tests/util/test\_logs.py                              |       55 |        0 |    100% |           |
| tests/visualise/\_\_init\_\_.py                       |        0 |        0 |    100% |           |
| tests/visualise/test\_worker.py                       |       20 |        0 |    100% |           |
| **TOTAL**                                             | **23892** |  **584** | **98%** |           |


## Setup coverage badge

Below are examples of the badges you can use in your main branch `README` file.

### Direct image

[![Coverage badge](https://raw.githubusercontent.com/fayers-ai/memory/python-coverage-comment-action-data/badge.svg)](https://htmlpreview.github.io/?https://github.com/fayers-ai/memory/blob/python-coverage-comment-action-data/htmlcov/index.html)

This is the one to use if your repository is private or if you don't want to customize anything.

### [Shields.io](https://shields.io) Json Endpoint

[![Coverage badge](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/fayers-ai/memory/python-coverage-comment-action-data/endpoint.json)](https://htmlpreview.github.io/?https://github.com/fayers-ai/memory/blob/python-coverage-comment-action-data/htmlcov/index.html)

Using this one will allow you to [customize](https://shields.io/endpoint) the look of your badge.
It won't work with private repositories. It won't be refreshed more than once per five minutes.

### [Shields.io](https://shields.io) Dynamic Badge

[![Coverage badge](https://img.shields.io/badge/dynamic/json?color=brightgreen&label=coverage&query=%24.message&url=https%3A%2F%2Fraw.githubusercontent.com%2Ffayers-ai%2Fmemory%2Fpython-coverage-comment-action-data%2Fendpoint.json)](https://htmlpreview.github.io/?https://github.com/fayers-ai/memory/blob/python-coverage-comment-action-data/htmlcov/index.html)

This one will always be the same color. It won't work for private repos. I'm not even sure why we included it.

## What is that?

This branch is part of the
[python-coverage-comment-action](https://github.com/marketplace/actions/python-coverage-comment)
GitHub Action. All the files in this branch are automatically generated and may be
overwritten at any moment.