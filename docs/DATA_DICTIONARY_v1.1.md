# 散场数据字典 v1.1 · IC-GRAPH-01 v1.0 送审附件

仅替代 v1.0 的图输入定义，其余域沿用旧版。此附件是契约字段正文。采用 UTF-8（允许 BOM），CSV 逗号、首行列名、按名读取，JSON 数组保持顺序，浮点数有限。下表默认必填，? 可缺，* 条件必填。s 字符串，i 整数，n 数，b 布尔，o 对象，[] 数组。CSV 对象按 JSON 解码，布尔为 true/false。ID 非空、区分大小写，在本表唯一，矩阵用二元键。经纬度 WGS84 十进制度，先经后纬。

## 公共证据列

节点、边、汇点、区、映射、步行、引导均携带。来源 ID 查 docs/evidence/README.md，分号分隔。未核输入参与推导时保留 UNVERIFIED。

|字段|类型|含义|
|---|---|---|
|status, evidence_ref|s,s|VERIFIED / DERIVED / UNVERIFIED，及来源 ID、相对路径或 URL。矩阵另允许 UNREACHABLE|
|assumed_value*, sensitivity_range*, verification_plan*|o,o,s|未核时三项必填。按字段记录假定、上下界或离散备选及核实留证步骤。无依据的子项 null，禁止插补|
|derivation_formula*, derivation_inputs*|s,o|计算行须有算法、单位及输入来源。图几何按输入内 basis 和图纸索引追溯|
|osm_version?, osm_timestamp?|s,s|OSM 版本字符串、ISO 8601 时间|

## graph.json 与 GeoJSON

根对象 nodes、edges 为对象数组。config_sha256 为配置字节 SHA256 小写十六进制字符串，freeze_status 字符串 FROZEN，stand_passage_width_variant 字符串 pre_2024 或 post_2024。GeoJSON 为 FeatureCollection，业务属性在 properties，geometry 为 Point 或 LineString，导出到图时坐标进入 coordinates。真实图无 synthetic 标志，禁止据此认定实测。

|域|字段|类型|含义|
|---|---|---|---|
|节点|node_id,type,level,name?|s|类别 zone/gate/stair/corridor/plaza/road/sink，楼层标称或 outdoor，名称可缺|
|节点|coordinates,x,y,is_exit|n[2],n,n,b|图中经纬度及其分量，出口标识。仅四门为真|
|节点|capacity?|i|同时容纳人数 ≥0，缺失或 null 表示无额外节点限容，0 禁止新增。汇点按 sinks.csv|
|节点|default_gate*,location_role*|s|zone 必填门 ID，sink 必填 roadside_access_proxy|
|节点|network_distance_m*,boundary*,ring_boundary_m?|n,b,n|室外圈层节点沿网距离 m、外圈截点标志、阈值 m|
|节点及边|ring*|i|室外圈层 500 或 1000 m|
|边|edge_id,segment_id,from,to,direction|s|有向 ID、共享物理段 ID、不同的起终节点 ID、固定 forward|
|边|coordinates|n[][2]|图中至少两点，沿 from 到 to|
|边|type|s|corridor 含平走通道、广场、室外人行与接驳，door 门洞，stair_up 上行，stair_down 下行。以有向通行类别取比流量|
|边|width,length,slope,capacity|n|有效净宽和沿程长 m 均正，坡度为有向高差/水平程，能力为净宽乘相应比流量 人/s|
|边|width_controlled?,parallel_of?|b,s|缺省不切换宽度，后者为可能共截面的边 ID，缺失无此标记|
|边|osm_highway?,osm_walk_class?|s|OSM 道路类别及步行分级|

## CSV 交换表

|表|字段|类型|含义|
|---|---|---|---|
|zones|zone_id,zone_name,level,default_gate|s|Z01–Z16、区名、层、四门之一|
|zones|seats,pop|i|情景人数，相等，400–900，总和 10000|
|zones_mapping|raw_id,raw_name,level,zone_id,seats|s,s,s,s,i|候选键、名称、层、归属区、分摊人数，按区守恒|
|sinks|sink_id,type,x,y|s,s,n,n|引用 sink 节点，metro/bus/taxi/lodging/walk_home，代理经纬度|
|sinks|capacity,service_rate|i,n|同时等候人数、有效人/s，均非负。床位配额独立|
|sinks|batch_size*,headway*|n,n|地铁公交正整数人/批与正间隔 s，出租平均人/车及每位 s/车，均正。住宿和步行两列必须空，按连续率|
|gate_walktimes|gate_id,zone_id,reachable|s,s,b|区至门，四门 × 16 区。门 ID 为 G_NORTH、G_SOUTH、G_INNER_1、G_INNER_2|
|gate_walktimes|distance_m*,walk_time_s*|n,n|可达必填，路线长 m、耗时 s|
|gate_walktimes|stairs_up?,stairs_down?,stair_width_m?,slope?|i,i,n,n|上下级数，最窄梯宽 m，净升高/水平程。未测空，无梯时级数为 0、梯宽空|
|gate_walktimes|distance_basis*,calculation_status*|s,s|估算必填，距离依据及 DERIVED。derivation_inputs.route_edge_ids 为有序边 ID 数组，graph_sha256 为原图摘要，matrix_file 指推导时的原矩阵|
|guide_points|point_id,x,y,standing_staff,coverage_radius_m,position_basis|s,n,n,i,n,s|点 ID、经纬度、可站人数、覆盖半径 m、定位依据|

CSV 空单元格与 JSON null 同义，按上表区分未知和不适用，0 只作数值。不通时 reachable=false、status=UNREACHABLE，距离时间空，derivation_inputs 附可达集、出边和图摘要。缺测不能转为不通。复核旁表的 new/old、误差、照片、签名和 target_day_schedule 等字段不进入内核。
