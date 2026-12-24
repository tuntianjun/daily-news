# -*- coding: utf-8 -*-
"""生成 2026-12-24「每日要闻」读者版 v0.6。

v0.6 变更（2026-12-24）：
1. 热搜榜只保留 TOP10（移除第 11 条及以后），文案标明 TOP 10。
2. 删除全部「AI 辅助整理」字样（卡片标签、Markdown 元信息行）。
3. 删除「本期来源」模块（页面 section、目录项、筛选联动与 Markdown 来源表）。
4. 删除页脚「本期共 17 个来源 · 全部条目附原文链接」文案。
5. 手机端适配：窄屏卡片/列表/表格/顶栏间距与字号优化，杜绝横向溢出。
6. 手机端点击术语弹窗展示释义（不再跳转页面滚动）；桌面端保持右栏定位高亮。
"""
import os
import html
import re
import datetime

import data_sources as ds

OUT = os.path.dirname(os.path.abspath(__file__))
HTML_PATH = os.path.join(OUT, "日推送_2026-12-24_初稿.html")
MD_PATH = os.path.join(OUT, "日推送_2026-12-24_初稿.md")
E = html.escape

NOW = datetime.datetime.now()
GEN = NOW.strftime("%Y-%m-%d %H:%M")
GEN_HM = NOW.strftime("%H:%M")

ISSUE = {
    "name": "每日要闻",
    "no": "第 001 期",
    "date": "2026 年 12 月 24 日 · 星期四",
    "date_short": "2026-12-24",
    "push_time": "09:00（北京时间）",
    "snap": "09:48",
}

# =====================================================================
# 来源配置：与 data_sources.py 注册表保持一致（级别 / 机构取自注册表）
# =====================================================================
BY_ID = {s["id"]: s for s in ds.SOURCES}
SRC_MAP = {
    "中国政府网": "P01", "新华社": "P05", "中国人民银行": "E01", "财政部": "E02",
    "人民日报": "R01", "人民网": "R02", "学习强国": "R03", "光明日报": "R04",
    "中国社会科学网": "R05", "全国哲学社会科学工作办公室": "R06",
    "科技日报": "K01", "中国科学院": "K02", "中国工程院": "K03", "科普中国": "K04",
    "科学网": "K06", "量子位": "A06", "WaytoAGI": "A04", "Cloudflare Blog": "D09",
    "GitHub Trending": "D01", "Hacker News": "D03", "百度热搜": "H02", "哔哩哔哩": "H04",
}
CATS = ["政治", "经济", "AI·开发", "人文社科", "科技", "热搜"]
CAT_CLS = {"政治": "", "经济": "", "AI": "", "开发": "", "人文社科": "cat-hum", "科技": "cat-sci", "热搜": "cat-hot"}
MERGED_CAT = {"AI": "AI·开发", "开发": "AI·开发"}  # 卡片标签 / 板块归类统一到合并板块


def smeta(name):
    """读取注册表中的来源元数据（级别 / 机构 / 获取方式）。"""
    sid = SRC_MAP[name]
    s = BY_ID[sid]
    return {"id": sid, "name": name, "org": s["org"], "tier": s["tier"], "label": s["label"],
            "url": s["url"], "access": s["access"]}


def tb(tier):
    return f'<span class="tb tb-{E(tier)}" title="{E(tier)} 级来源">{E(tier)}</span>'


def schip(name):
    m = smeta(name)
    return f'<span class="schip">{E(name)}{tb(m["tier"])}</span>'


def src_chips(names):
    return "".join(schip(n) for n in names)


# =====================================================================
# 正文数据（均按发布时间窗口纳入：2026-12-23 09:00 → 本期生成时刻）
# =====================================================================

POL_CARD = {
    "id": "pol", "cat": "政治", "kind": "官方日程",
    "title": "澜沧江—湄公河合作第五次领导人会议将于 12 月 27—29 日在桂林举行",
    "meta": "中国政府网 / 新华社 · 2026-12-23 15:42 · 外交部宣布",
    "summary": "外交部 12 月 23 日宣布，澜沧江—湄公河合作第五次领导人会议将于 12 月 27 日至 29 日在广西桂林举行，国务院总理李强与泰国总理阿努廷共同主持。柬埔寨首相洪玛奈、老挝总理沙伦赛、缅甸总统敏昂莱、越南总理黎明兴应邀与会。",
    "signals": [
        "年末最后一场周边多边领导人会议，总理级规格、由外交部对外宣布，属年度议程内的机制性会议，而非危机应对型会议。",
        "共同主持人为李强与泰国总理阿努廷，对应中国与泰国为现任共同主席国，是澜湄机制“双主席”安排的延续。",
        "可跟踪的落点：会议是否发表联合宣言或新的五年行动计划类成果文件，水资源、跨境经济合作是否被再次点名；本期不作结果预测。",
    ],
    "ext": [
        ("机制背景", "2014 年 11 月，中国在第 17 次中国—东盟领导人会议上提出建立澜湄合作机制；2016 年 3 月首次领导人会议在海南三亚举行，机制正式启动。成员为中国、柬埔寨、老挝、缅甸、泰国、越南六国。"),
        ("历次会议", "第一次 2016-03 三亚；第二次 2018-01 金边；第三次 2020-08（视频方式）；第四次 2023-12-25（视频方式）；本次为第五次。截至 2026 年 4 月，六国已举行 4 次领导人会议、10 次外长会。"),
        ("合作框架", "“3+5 合作框架”：政治安全、经济和可持续发展、社会人文三大支柱；互联互通、产能、跨境经济、水资源、农业和减贫五个优先领域。2018 年第二次领导人会议将其升级为“3+5+X”。"),
        ("支撑平台", "澜湄合作专项基金；澜湄水资源合作中心、澜湄环境合作中心、澜湄农业合作中心、全球湄公河研究中心、澜湄青年交流合作中心；六国外交部均设澜湄合作国家秘书处或协调机构。"),
        ("影响", "议题覆盖跨境贸易、互联互通与水资源，与基建物流、跨境结算、农业水利等话题相关；成果文件落地前不作业务或投资判断。"),
    ],
    "links": [("澜湄合作中国秘书处《关于澜沧江—湄公河合作》", "https://www.lmcchina.org/gylmhz/jj/202512/t20251222_11777830.html")],
    "src": "中国政府网", "more": ["新华社"],
    "url": "https://www.gov.cn/yaowen/liebiao/202612/content_7089564.htm",
}

POL_BRIEF = {
    "tag": "政情简讯",
    "title": "习近平对全国老干部工作作出重要指示",
    "text": "全国老干部工作先进集体和先进个人表彰大会 23 日在京召开。习近平强调强化政治引领、管理监督、激励关怀，扎实做好服务保障，努力让广大老干部生活幸福、老有所为；蔡奇出席并讲话。大会表彰 99 个先进集体、297 名先进个人。",
    "meta": "中国政府网 / 新华社 · 2026-12-23 13:22",
    "url": "https://www.gov.cn/yaowen/liebiao/202612/content_7089547.htm",
    "src": "中国政府网", "more": ["新华社"],
    "signals": [
        "总书记作重要指示、中央政治局常委蔡奇出席讲话，属党内表彰大会的最高规格配置。",
        "落点在“离退休干部党的建设”与服务保障，并要求“以实际行动迎接党的二十一大胜利召开”，把老干部工作与下一阶段党内政治议程衔接。",
    ],
    "ext": [
        ("背景", "全国老干部工作先进集体和先进个人表彰大会 12 月 23 日在京召开；蔡奇讲话要求深入学习贯彻党的二十届五中全会精神，以离退休干部党的建设为引领。"),
        ("口径提示", "属党务与干部工作范畴，与养老金、医保等民生待遇调整不是同一政策口径，读者勿混同。"),
    ],
}

ECO_CARD = {
    "id": "eco", "cat": "经济", "kind": "政策原文",
    "title": "财政部印发指导意见，加快推进会计数智化",
    "meta": "财政部·会计司 · 财会〔2026〕19 号 · 文件落款 2026-12-14 · 网站发布 2026-12-23",
    "summary": "财政部印发《关于加快推进会计数智化工作的指导意见》（财会〔2026〕19 号），提出经过“十五五”时期努力，基本建成标准统一、安全可控、智能高效的会计数智化体系，并从完善制度规范、健全数据标准、加强内控与监管、培养人才等方面作出部署。",
    "signals": [
        "监管层把“AI 进会计”落成可操作议程：以《会计改革与发展“十五五”规划》（财会〔2026〕13 号）和《国家信息化“十五五”规划》为依据，从 2009 年以来的“会计信息化”过渡到“会计数智化”。",
        "先立标准、再谈智能：文件把制度规范、数据标准、评价办法排在应用前面，并要求严格遵守会计法、注册会计师法以及数据处理、网络安全、个人信息保护等规定——“安全可控”写在“智能高效”之前。",
        "对财务、审计、财务软件与 AI 产品团队：准入点是数据标准兼容与法规合规，而不是单点功能。",
    ],
    "ext": [
        ("政策脉络", "2009 年《关于全面推进我国会计信息化工作的指导意见》（财会〔2009〕6 号）→《会计信息化工作规范》（财会〔2024〕11 号）、《会计软件基本功能和服务规范》（财会〔2024〕12 号）→ 本文件（财会〔2026〕19 号）。"),
        ("关联任务", "修订会计基础工作规范；修订《会计档案管理办法》（财政部 国家档案局令第 79 号），规范电子会计档案单套管理；探索企业财务报告单一来源制度；建立会计数智化评价办法与指标体系；健全电子凭证、管理会计、内部控制报告等数据标准；推动与财政、金融、税务、审计、国资监管的数据标准衔接。"),
        ("影响", "会计软件、ERP、财务共享与审计服务商将面对标准改造周期；单位侧将迎来评价试点与案例征集。"),
    ],
    "src": "财政部",
    "url": "https://kjs.mof.gov.cn/zhengcefabu/202612/t20261222_4007096.htm",
}

PBC = {
    "title": "数据速览｜央行 2026 年 11 月金融市场运行情况",
    "meta": "中国人民银行 · 2026-12-23 18:00",
    "stats": [
        ("3,152.7 亿元", "同业拆借日均成交，同比 -15.3%"),
        ("1.29%", "DR001 月加权平均，环比 +1bp"),
        ("1.58%", "10 年期国债收益率（11 月末）"),
    ],
    "line": "债券回购日均成交 7.2 万亿元（同比 -4.0%）；政府债券净融资 12,976.8 亿元（同比多 899.7 亿元），企业债券净融资 -314.1 亿元（同比少 4,458.8 亿元）；10 年期与 1 年期国债收益率利差 41 个基点，环比收窄 7 个基点。",
    "signals": [
        "资金面平稳：DR001 月加权平均 1.29%、环比仅升 1 个基点；与公开市场隔夜逆回购操作利率的利差日均 4 个基点，R001 与 DR001 的利差日均 7 个基点，银行与非银的隔夜融资价差很小。",
        "债市量增：现券成交 45.7 万亿元、同比增 33.4%；10 年期国债收益率 1.58%，但 10 年与 1 年期限利差收窄 7 个基点至 41 个基点。",
        "融资结构分化：政府债券净融资同比多 899.7 亿元，企业债券净融资为负（-314.1 亿元，同比少 4,458.8 亿元）。",
    ],
    "ext": [
        ("口径", "DR001 为银行业存款类金融机构间利率债隔夜质押式回购月加权平均利率；R001 为银行间市场隔夜质押式回购月加权平均利率。"),
        ("关联数据", "同业拆借未到期余额 1.0 万亿元、债券回购未到期余额 10.5 万亿元；债券市场托管余额 213.9 万亿元；前 11 个月熊猫债累计发行 2,902.1 亿元，新增 42 家境外机构进入银行间债券市场；11 月末人民币对美元汇率收盘价 6.6527，较上月末升值 0.05%。"),
        ("政策背景", "2026 年 12 月中央经济工作会议提出 2027 年实施适度宽松的货币政策（12-10 公报，窗口外，仅作背景引用）。"),
    ],
    "note": "月度数据只做事实摘要，不构成利率或配置建议。",
    "src": "中国人民银行",
    "url": "https://www.pbc.gov.cn/goutongjiaoliu/113456/113469/2026122316001575299/index.html",
}

BRICS = {
    "tag": "财经简讯",
    "title": "财政部：中国将于 2027 年接任金砖国家主席国",
    "text": "财政部部长助理常军红 12 月 21 日以视频方式出席 2026 年第三次金砖国家财政和央行副手会议（印度主持）并发言，表示中国将于 2027 年接任金砖国家主席国，将开启金砖合作第三个“金色十年”，并介绍了对 2027 年金砖财金合作重点方向的初步设想。通稿于 12 月 23 日发布。",
    "meta": "财政部 · 2026-12-23 发布（会议 12-21）",
    "url": "https://www.mof.gov.cn/zhengwuxinxi/caizhengxinwen/202612/t20261223_4007178.htm",
    "src": "财政部",
    "signals": [
        "2027 年中国主办金砖领导人会晤，财金渠道（财长和央行行长会议、财政和央行副手会议）将由中国牵头筹办，议程设置权回到中方。",
        "2026 年主席国印度的财金合作成果与中方 2027 年设想进入交接期。",
    ],
    "ext": [
        ("背景", "金砖国家 2026 年主席国为印度，中国将于 2027 年接任；财政部通稿以“开启金砖合作第三个‘金色十年’”表述。"),
        ("关联机制", "金砖国家财长和央行行长会议、财政和央行副手会议；新开发银行、金砖国家应急储备安排。"),
        ("影响", "对关注多边金融、跨境支付与大宗商品本币结算的读者，2027 年财金议程值得跟踪；具体议题以官方通稿为准。"),
    ],
}

AI_CARD = {
    "id": "ai", "cat": "AI", "kind": "授权转载 · 厂商供稿",
    "title": "AI 辅助设计的帕金森干细胞新药 ALC01 获 FDA 临床试验许可",
    "meta": "量子位（获授权转载，内容由阿里提供）· 2026-12-23 12:53",
    "summary": "西湖大学刘晓东团队与阿里达摩院基于“启元”虚拟干细胞 AI 模型研制的帕金森病干细胞新药 ALC01，获美国 FDA 新药临床试验申请（IND）许可。模型基于 1,444 套完整实验流程、超 1,900 万个细胞数据训练，可预测干细胞 20 天内超 400 亿种变化，用于筛选定向分化方案。报道为厂商供稿、授权转载，疗效与比较数据未经独立验证。",
    "signals": [
        "AI for Science 从“预测单次反应”走到“调控整条制备工艺”：模型把分子组合、剂量、操作节点与顺序、培养基条件一并建模，输出直接用于新药临床试验申请（IND）。",
        "中国团队把大模型用在细胞药制备环节；“启元”（干细胞分化）与 7 月发布的“归元”（细胞重编程）组成平台，适应症已扩展至癫痫、渐冻症、脑卒中。",
        "需要打折扣的部分：“核心指标达同类 3—5 倍”等比较数据来自企业供稿；IND 获批是监管节点事实，不等于药物有效或获批上市。",
    ],
    "ext": [
        ("背景", "iPSC（诱导多能干细胞）技术获 2012 年诺贝尔生理学或医学奖；帕金森病以脑内多巴胺能神经元退变死亡为特征，现有药物无法补回细胞，细胞替代疗法因此受关注。"),
        ("行业对照", "据量子位同日另一篇报道，OpenAI 推出生命科学推理模型 GPT-Rosalind，Anthropic 提出 270 个生物学猜想与 1 亿美元验证基金——生命科学正成为大模型竞争焦点（媒体表述，未独立核实）。"),
        ("影响", "对医药与 AI for Science 读者：跟踪虚拟细胞模型的方法学与审评证据；对普通读者：IND 只是进入人体试验的许可。"),
    ],
    "src": "量子位",
    "url": "https://www.qbitai.com/2026/12/518946.html",
}

DEV_CARD = {
    "id": "dev", "cat": "开发", "kind": "第一方工程博客",
    "title": "Cloudflare 提出 TEPD 分离架构：把 tokenizer 与视觉编码器也拆出 prefill",
    "meta": "Cloudflare Blog · 2026-12-24 04:11（北京时间）· 工程博客",
    "summary": "Cloudflare 在服务多模态开源权重模型时，把 tokenizer 与视觉编码器从 prefill 中拆出为独立可扩展的服务，形成 tokenize-encode-prefill-decode（TEPD）分离架构。其称在 DeepSeek-V4.1-Flash-1214 的生产部署上，p95 首 token 延迟（TTFT）降低 51.9%，每秒处理的 prompt token 增加 24.2%（厂商自测）。",
    "signals": [
        "多模态推理的瓶颈不只在 GPU：分词是 CPU 密集操作，单个 tokenizer worker 会让大请求堵住后面的小请求；视觉编码器常驻显存又挤占 KV cache。拆开后 tokenizer 全部跑在 CPU 上，4 个单 GPU 编码器副本就支撑了全部生产流量。",
        "更重要的收益是路由：拆出独立阶段后，负载均衡器可按 KV cache 命中情况做路由（无需 session affinity），并跳过重复的图片预处理与视觉编码。",
    ],
    "ext": [
        ("概念链", "PD 分离（prefill 计算密集、decode 访存密集）→ 多模态预处理（图像缩放归一化、视觉编码器）→ TEPD。"),
        ("三类缓存", "图像元数据缓存、图像 embedding 缓存、KV cache（Cloudflare 用 Mooncake 在 prefill pod 间共享 KV）。"),
        ("关联实现", "tokenizer 服务复用 vLLM 的独立渲染入口（launch render）；因 DeepSeek 的视觉网格由图像尺寸决定，tokenizer 仅凭图片元数据与哈希即可预留 token 位置。"),
        ("影响", "自建推理或做成本优化的团队可评估“拆哪一段、省在哪里、代价是什么”（跨服务传输与负载均衡复杂度上升）。"),
    ],
    "src": "Cloudflare Blog",
    "url": "https://blog.cloudflare.com/tepd-disaggregation/",
}

OBS_AI = [
    {
        "tag": "观察 · 社区精选",
        "title": "WaytoAGI 12 月 23 日精选 9 篇：Claude 5.6 实测与 DeepMind 复盘",
        "text": "含 Claude Opus 5.6 / Sonnet 5.6 与 GPT-6.3 Astra 的实测对比、Google DeepMind “28 天连发两代前沿模型”复盘、8 个 AI 视频玩法等。社区精选与个人实测，非官方结论；社区焦点正从“谁发了新模型”转向同代模型横评。",
        "url": "https://www.waytoagi.com/picks/daily-20261223",
        "meta": "waytoagi.com · 2026-12-23（页面仅标日期）· 9 篇",
        "src": "WaytoAGI",
    },
    {
        "tag": "观察 · 厂商发布",
        "title": "量子位：无界前沿 FX-Bio-1215 生物信息大模型接入深势科技“玻尔”平台",
        "text": "覆盖基因组、转录组、蛋白组等 20 余种方向，称多项评测超越 GPT-6 Astra、Opus-5.5 等；模型 API 将于近期开放。属厂商自测与推广稿，未经独立复现。",
        "url": "https://www.qbitai.com/2026/12/518952.html",
        "meta": "量子位 · 2026-12-23 13:21",
        "src": "量子位",
    },
]

# ---------------- 新增：人文社科 ----------------
HUM_CARD = {
    "id": "hum", "cat": "人文社科", "kind": "权威媒体 · 文博考古",
    "title": "“万里同归”成果展亮相国博：近 400 件（套）流失文物集中亮相",
    "meta": "人民日报 2026-12-24 第 01 版 · 光明日报 2026-12-24 01:40 · 学习强国 12-24 首页同题（转新华社）",
    "summary": "“万里同归——新时代文物追索返还成果展”12 月 22 日在国博开幕，近 400 件（套）回归文物集中展示新时代流失文物追索返还的实践成果；党的十八大以来数千件流失文物回归，我国已与 27 国签署防止文物盗掘及非法进出境的政府间协定。",
    "signals": [
        "从“个案谈判”到“制度通道”：展览把追索路径拆成外交协商、跨国诉讼、执法合作、捐赠回购四条；法治底座是 2024 年新修订文物保护法首次写入流失文物追索返还条款，并与“十五五”规划纲要“深化文物追索返还国际合作”衔接。",
        "规则供给是更长线的信号：2014 年《敦煌宣言》→ 2024 年联合 18 个文物原属国发布《青岛建议书》，把“殖民背景下流失文物”的返还话语推进国际规则讨论；法国 2026 年 5 月立法、12 月公布实施计划，说明主要收藏国的程序也在松动（据光明日报报道）。",
        "可跟踪的落点：展览展期与是否公布新的追索清单、双边协定；文物“回家”后的保护修复与展陈合作（湖南省博物馆已以子弹库帛书回归为契机拓展中美合作）。",
    ],
    "ext": [
        ("展览信息", "由中央宣传部、外交部、文化和旅游部指导，国家文物局主办，分“勠力协志 共筑归途”“笃行致远 众合归珍”“丹忱寸心 四海同音”三个单元；12 月 22 日开幕，中宣部部长李书磊出席并致辞（新华社）。"),
        ("关键数据", "2012 年以来累计侦破文物犯罪案件 2.4 万起；2018 年至今全国海关累计查获移交文物 1.5 万件（套）；我国已与 27 个国家签署防止文物盗窃、盗掘及非法进出境的政府间协定（新华社）。"),
        ("典型案例", "2019 年日本“曾伯克父”青铜组器被阻断拍卖并追索回国；2023 年美国回归的丰邢叔簋；2025 年 5 月子弹库战国帛书《五行令》《攻守占》从美国回归；2026 年澳大利亚国家美术馆返还北宋皇陵永裕陵武官像头部、永昌陵文官像头部；2026 年 7 月韩国赠还清代石狮一对。"),
        ("国际对照", "法国 2026 年 5 月通过简化非法所获文物归还程序的法律，12 月公布行动计划，要求相关公共机构开展馆藏来源研究（光明日报 12-24）。"),
        ("影响", "对文博、考古、文化遗产数字化与涉外法律团队：追索证据链依赖溯源研究与法律研究，相关课题、展览与出版需求上升；文物返还也将带动中外文化遗产合作。"),
    ],
    "links": [
        ("人民日报《文物回家 文脉新辉》", "https://paper.people.com.cn/rmrb/pc/content/202612/24/content_30199300.html"),
        ("光明日报《“每一次成功追索，都是历史正义的兑现”》", "https://news.gmw.cn/2026-12/24/content_39171960.htm"),
    ],
    "src": "人民日报", "more": ["光明日报", "学习强国"],
    "url": "https://paper.people.com.cn/rmrb/pc/content/202612/24/content_30199300.html",
}

HUM_BRIEFS = [
    {
        "tag": "学术动态",
        "title": "中国社会科学报：促进人工智能与考古学交叉融合",
        "text": "12 月 20 日，“人工智能时代考古学科高质量发展座谈会”在济南举行（山东大学考古学院主办），会上发布《人工智能考古导论》（网络版）。与会学者认为 AI 为复原古代社会、探究文明演进提供了新手段，但应坚持考古学学科主体性、研究可重复性与考古论证的可检验性。",
        "meta": "中国社会科学网-中国社会科学报 · 2026-12-23 · 记者张清俐、实习生张新怡",
        "url": "https://www.cssn.cn/skgz/bwyc/202612/t20261223_6085818.shtml",
        "src": "中国社会科学网",
        "signals": [
            "学界给 AI 考古划边界：以考古学问题为出发点，强调“可重复、可检验”，而不是用技术演示替代论证。",
            "学科训练在变：数据科学、统计推断等基础训练被建议纳入考古学教育。",
        ],
        "ext": [
            ("概念", "人工智能考古：用机器学习、计算机视觉等方法处理海量考古资料，从器物分类、遗址预测到文本释读，用于发现新关联、提出新问题。"),
            ("学者观点", "李新伟（中国社科院学部委员）：AI 为复原古代社会、探究文明演进提供新手段；段天璟（吉林大学）：交叉融合关键在共同的问题意识与方法自觉；郎剑锋（山东大学）：AI 考古应以考古学问题为出发点，使专业判断在新技术条件下依然成立。"),
        ],
    },
    {
        "tag": "教育 · 数字人文",
        "title": "福建师范大学发布“大千新文科大模型”，把证据链要求写进工具流程",
        "text": "福建师范大学发布面向新文科研究的科研大模型“大千新文科大模型”，由该校黄忠杰团队联合网龙公司建设，集跨语种阅读、引证锚点、多模态证据溯源、知识图谱与专业学术写作于一体，已完成开发并开展内部试用。",
        "meta": "人民网－人民日报海外版 · 2026-12-24 08:31 · 据新华社福州电（记者李慧颖）",
        "url": "http://edu.people.com.cn/n1/2026/1224/c1006-40857002.html",
        "src": "人民网",
        "signals": [
            "人文研究的 AI 路线之争：不追求“一键成文”，而是把引证锚点、证据溯源、来源回读嵌入流程——“机器提供线索，学者保留判断”。",
            "数据规模披露：已积累约 1.35 亿段文本、160 万张图像、3459.8 万个知识锚点、9662.5 万条检索向量；同期还发布了聚焦两岸文化融合的垂直模型“同源观澜”。",
            "待核项：模型评测与效果尚未见公开论文或第三方测评，暂按“机构发布”处理，不作能力比较。",
        ],
        "ext": [
            ("背景", "福建师范大学同期建成“台湾历史与文化数字博物馆”“中国与琉球历史数字博物馆”等平台，以地方高校特色学科服务国家战略。"),
            ("影响", "对数字人文与出版、档案、博物馆机构：可跟踪其证据溯源机制与语料授权方式；“知识锚点 + 多模态检索”的落地成本值得评估。"),
        ],
    },
]

HUM_MINI = [
    {"tag": "学习强国 · 理论与实践", "title": "扎实做好新时代基层工作",
     "text": "", "meta": "学习强国 · 2026-12-23 · 平台页面索引，正文需在平台内查看",
     "url": "https://www.xuexi.cn/xxqg.html?id=a05a5196c49f45798bbae6b34ae97f9f", "src": "学习强国"},
    {"tag": "学习强国 · 理论与实践", "title": "中华优秀传统文化融入高校思政教育路径探索",
     "text": "", "meta": "学习强国 · 2026-12-23 · 平台页面索引，正文需在平台内查看",
     "url": "https://www.xuexi.cn/xxqg.html?id=a05a5196c49f45798bbae6b34ae97f9f", "src": "学习强国"},
    {"tag": "学习强国 · 理论与实践", "title": "构建地域特色鲜明的“大思政课”育人共同体",
     "text": "", "meta": "学习强国 · 2026-12-23 · 平台页面索引，正文需在平台内查看",
     "url": "https://www.xuexi.cn/xxqg.html?id=a05a5196c49f45798bbae6b34ae97f9f", "src": "学习强国"},
]

# ---------------- 新增：科技 ----------------
SCI_CARD = {
    "id": "sci", "cat": "科技", "kind": "权威媒体 · 国家重大科技基础设施",
    "title": "高能同步辐射光源（HEPS）通过国家验收，面向全球开放共享",
    "meta": "科技日报 2026-12-23 14:51 · 光明日报 2026-12-24 01:35 · 科普中国 2026-12-23（据新华社）",
    "summary": "12 月 23 日，国家重大科技基础设施高能同步辐射光源（HEPS）通过国家验收，启动正式运行并面向全球开放共享。它是我国首个高能量同步辐射光源、亚洲首个第四代同步辐射光源，运行能量 6GeV，首期建设 14 条公共线站。",
    "signals": [
        "从“建成”到“开放共享”：验收即面向全球科研和产业用户开放课题申请，装置进入机时分配与课题征集阶段；对材料、能源、芯片、生物医药等课题组，这是可申请机时的增量资源。",
        "指标要分两层看：6GeV、设计发射度不超过 60 皮米·弧度、首期 14 条线站、最多 90 条属工程与验收指标；“全球实测亮度最高”是验收委员会与装置方评价，具体线站能力以后续用户成果为准。",
        "工程意义在自主化：回注型在轴置换注入方案、“芒果”型扭摆器、毫米级小孔径真空盒镀膜等关键技术自研，指向第四代光源的国产化链条。",
    ],
    "ext": [
        ("装置概况", "国家发展改革委批复立项，中国科学院、北京市共建，中科院高能物理研究所承担建设；2019 年 6 月在怀柔科学城破土动工，2024 年 10 月发射第一束光，2025 年 12 月启动试运行，2026 年 12 月 23 日通过国家验收。"),
        ("试运行数据", "截至 2026 年 12 月 12 日，已支持国内外 200 余个单位完成 900 余项课题实验，提供用户机时 25000 余小时，产生 2.38PB 科学数据，覆盖锂电池、光伏、脑科学、动态压缩、3D 打印与航空发动机部件检测等方向。"),
        ("技术要点", "电子在周长约 1.36 公里的储存环中被加速到接近光速，转弯时沿切线发出高能 X 射线；发射度越低，电子束越紧凑、光越亮越集中，第四代光源的发射度从几千皮米·弧度降到几十皮米·弧度量级。"),
        ("应用方向", "具备纳米级空间分辨、皮秒级时间分辨和毫电子伏特级能量分辨，可服务航空航天、能源环境、芯片半导体、生物医药等；依托装置的高通量蛋白质晶体学筛选平台、超高精度光学面形检测已开始对接产业。"),
        ("影响", "对产业与科研用户：关注后续线站规划与公开的机时申请流程，而非仅看整机指标；对读者：“通过国家验收”是工程节点，不是成果结论。"),
    ],
    "links": [
        ("科技日报《高能同步辐射光源通过国家验收——全球用户共享的“超级X光机”上岗》", "https://www.stdaily.com/web/gdxw/2026-12/23/content_634775.html"),
        ("光明日报《比太阳亮万亿倍 高能同步辐射光源通过国家验收》", "https://news.gmw.cn/2026-12/24/content_39171951.htm"),
    ],
    "src": "科技日报", "more": ["光明日报", "科普中国"],
    "url": "https://www.stdaily.com/web/gdxw/2026-12/23/content_634775.html",
}

SCI_BRIEFS = [
    {
        "tag": "平台动态",
        "title": "“学习强国”AI 频道上线，发布“五大核心行动计划”",
        "text": "12 月 23 日，“学习强国”AI 频道上线发布会暨人工智能创新发展论坛在北京举行。频道以“让更多人听懂 AI、学会 AI、用好 AI”为目标，现场发布 AI 内容共创、智能学习助手、文化数字化创新、AI 春晚共创与全民美育“五大核心行动计划”，并启动生态伙伴计划。",
        "meta": "学习强国 · 12 月 24 日电（活动 12-23）· 记者谷雪、常金光、杨嘉熙，通讯员徐雨姗",
        "url": "https://article.xuexi.cn/articles/index.html?art_id=16526911957341721478&item_id=16526911957341721478",
        "src": "学习强国",
        "signals": [
            "国家级学习平台把 AI 通识做成常设频道，并以“行动计划 + 生态伙伴”方式推进，科普与公共文化是切入口。",
            "口径提示：属平台上线与活动信息，五大行动计划的具体项目与时间表待平台后续披露。",
        ],
        "ext": [
            ("组织", "指导单位：中宣部宣传舆情研究中心；主办：“学习强国”学习平台；承办：北京光启象限科技文化有限公司（学习强国 AI 频道运营方）。"),
            ("日期核验", "学习强国文章页标注的发布日期为 2025-12-25，与正文“12 月 24 日电”不一致；按正文电头计入本期窗口，待平台修正。"),
            ("论坛设置", "智绘视界——AI 艺术与公共文化创新；产业透视镜——AI 与新质生产力；AI 研习社——AI+ 教育的师资建设；强国 AI 计划——创新创业青年人才。"),
        ],
    },
    {
        "tag": "政策速递",
        "title": "两部门：鼓励创新联合体开展关键数智技术攻关",
        "text": "国家发展改革委、国家数据局 12 月 23 日联合发布《关于开展数据赋能服务业扩能提质行动的通知》，围绕生产性服务业转型升级、生活性服务业提质惠民、开放合作、夯基四方面部署 16 项举措；鼓励国家实验室、企业、科研院所等组建创新联合体攻关关键数智技术，布局概念验证与中试平台。",
        "meta": "科技日报 · 2026-12-23 21:17 · 记者刘园园",
        "url": "https://www.stdaily.com/web/gdxw/2026-12/23/content_635090.html",
        "src": "科技日报",
        "signals": [
            "政策工具指向“最后一公里”：概念验证 + 中试平台，针对数智技术“测试集好看、业务环境不稳”的落地难题。",
            "对企业的落点：创新联合体意味着以真实业务场景和数据换技术合作，服务业数智化项目可关注配套申报。",
        ],
        "ext": [
            ("专家解读", "中科院科技战略咨询研究院副研究员张越：实验环境的性能不等于实际应用能力，适用性、稳定性与规模化能力需经概念验证和中试检验。"),
            ("配套服务", "通知还提出完善知识产权数据服务体系（专利动态追踪、侵权监测），培育数字化认证机构，探索认证全过程数字化管理与数据可追溯。"),
        ],
    },
    {
        "tag": "数据发布",
        "title": "生成式人工智能用户规模达 7.11 亿人，普及率 50.6%",
        "text": "12 月 23 日，第 58 次《中国互联网络发展状况统计报告》发布：截至 2026 年 9 月，我国网民规模 11.34 亿人、互联网普及率 80.7%；生成式人工智能用户规模达 7.11 亿人、普及率 50.6%；40 岁及以上用户占比合计 35.7%，较 2025 年 12 月提高 5.4 个百分点。",
        "meta": "光明日报 · 2026-12-24 01:35 · 记者王美莹、刘坤",
        "url": "https://news.gmw.cn/2026-12/24/content_39171965.htm",
        "src": "光明日报",
        "signals": [
            "AI 普及率过半：从“新鲜事”变成半数国民的日常工具，竞争焦点转向使用深度与场景落地。",
            "用户结构在变：40 岁及以上占比提升 5.4 个百分点，适老化与中老年场景是增量。",
            "交互在迁移：报告提到用户从“自己动手”转向“交给智能体”，“人找信息”逐步让位于“AI 给答案”。",
        ],
        "ext": [
            ("发布方", "由中国互联网络信息中心（CNNIC）发布，数据截至 2026 年 9 月；同题报道见人民网 12-24《我国生成式人工智能用户规模达 7.11 亿人》。"),
            ("口径", "“生成式人工智能用户规模”为报告口径，不等同于“用过任一 AI 功能”；引用时须注明报告期与发布日。"),
        ],
    },
]

SCI_MINI = [
    {"tag": "科普中国 · 前沿", "title": "比太阳亮万亿倍，中国高能同步辐射光源向全球开放",
     "text": "科普中国 12 月 23 日转发新华社稿：HEPS 自 2019 年 6 月破土动工，2025 年底达到验收指标，建设周期 6 年半；自 2025 年 12 月试运行以来，已支持国内外 200 余个单位完成 900 余项课题实验。",
     "meta": "科普中国 · 2026-12-23 · 内容来自新华社（记者刘祯）",
     "url": "https://www.kepuchina.cn/article/articleinfo?business_type=100&classify=0&ar_id=782870", "src": "科普中国"},
    {"tag": "光明日报 · 科技", "title": "微厘空间低轨卫星系统 07 组 01 星、02 星成功发射",
     "text": "12 月 22 日 2 时 37 分，在酒泉卫星发射中心使用快舟一号甲运载火箭发射，卫星顺利进入预定轨道，发射任务取得圆满成功。",
     "meta": "光明日报 · 2026-12-23 01:50（《光明日报》12-23 08 版）· 新华社发",
     "url": "https://tech.gmw.cn/2026-12/23/content_39169109.htm", "src": "光明日报"},
    {"tag": "光明日报 · 科技", "title": "我科学家把“压力”锁进忆阻器，芯片向“存算一体”再迈一步",
     "text": "西湖大学郑小睿、郭成辰实验室用一对“顶对顶”纳米尖锥，把应变锁进二维铁电忆阻器阵列，为低功耗“边算边存”器件提供新路径；相关成果于日前发表。",
     "meta": "光明日报 · 2026-12-23 01:50 · 记者晋浩天",
     "url": "https://tech.gmw.cn/2026-12/23/content_39169108.htm", "src": "光明日报"},
    {"tag": "光明日报 · 科技", "title": "我国最长海底公路隧道服务隧道实现贯通",
     "text": "据光明日报 12 月 24 日报道，我国最长海底公路隧道服务隧道实现贯通。",
     "meta": "光明日报 · 2026-12-24 · 标题级收录（未展开正文）",
     "url": "https://politics.gmw.cn/2026-12/24/content_39172274.htm", "src": "光明日报"},
]

# (仓库, 今日新增, 总星数, 语言, 一句简介)
TREND_ROWS = [
    ("NVIDIA/NOCA", "+2,957", "11,216", "Python", "在隔离目标机上并行运行电脑操作型 AI Agent 的安全研究工具包"),
    ("nextlevelbuilder/ui-ux-pro-max-skill", "+1,249", "168,587", "Python", "为 AI 编程助手提供跨平台 UI/UX 设计规范的 skill"),
    ("kalil0321/reverse-api-engineer", "+851", "8,665", "Python", "录制网站访问流量后自动生成带类型的 API 客户端"),
    ("ruvnet/RuView", "+649", "110,079", "Rust", "用普通 WiFi 信号实现空间感知、存在检测与体征监测"),
    ("earendil-works/pi", "+526", "128,991", "TypeScript", "可自行改造的极简 Agent 脚手架与编码 CLI"),
    ("alibaba/open-code-review", "+414", "60,393", "Go", "读取 Git diff 产出逐行评审意见的 AI 代码评审 CLI"),
    ("mrdoob/three.js", "+150", "122,306", "JavaScript", "浏览器端通用 3D 图形库"),
    ("n8n-io/n8n", "+139", "215,158", "TypeScript", "可视化与代码结合的工作流自动化及 AI Agent 编排"),
    ("vllm-project/vllm", "+55", "99,429", "Python", "高吞吐、省显存的 LLM 推理与服务引擎"),
]

OBS_HN = {
    "tag": "观察 · 社区情绪",
    "title": "Hacker News 今日：字体里的操作系统 931 分；对 OpenAI 模型策略的讨论 423 分；Rust 跑赢 CUDA 300 分",
    "text": "Shellvetica 是在字体里运行的可移植操作系统（931 分）；Tell HN: OpenAI is nerfing their models too 423 分；VectorWare 称用普通 Rust 在 GPU 上比优化 CUDA 库快约 18%（300 分）；Show HN: Inferrax，Rust + Metal 4.1 的 LLM 引擎（301 分）。分数为 09:48 抓取值，只代表讨论热度，不构成事实确认。",
    "url": "https://news.ycombinator.com/",
    "meta": "news.ycombinator.com · 2026-12-24 09:48 抓取（均发布于窗口内）",
    "src": "Hacker News",
}

# 百度热搜实时榜 TOP10（2026-12-24 10:57 抓取，仅保留前 10 条）：(热搜名称, 简要总结)
WATCH_ROWS = [
    ("努力让广大老干部生活幸福、老有所为", "全国老干部工作先进集体和先进个人表彰大会 23 日在京召开，习近平总书记作出重要指示，强调扎实做好服务保障。"),
    ("山西化工厂爆炸致5人失联1人轻伤", "12 月 23 日 22 时 10 分许，山西新绛德鑫化工有限公司发生爆炸，造成 5 名工人失联、1 名工人轻伤。"),
    ("“结婚22年两儿子非亲生”最新进展", "山东淄博“两儿子非亲生”事件进入再审阶段，前妻提交情况说明否认相关指控。"),
    ("高能同步辐射光源通过国家验收", "高能同步辐射光源 23 日通过国家验收正式运行，可穿透厚钢板、为高铁车轮内部探伤。"),
    ("女子11年前农村结婚照走红", "一女子分享 11 年前农村结婚照走红，因年代感与婚姻信仰打动网友。"),
    ("事关你的钱袋子！年底这些事抓紧做", "年底前需确认 2027 年度个税专项附加扣除、缴纳城乡居民医保等，逾期可能影响待遇。"),
    ("山西新绛化工厂有二次爆炸风险", "爆炸致周边房屋玻璃破碎、村民受伤，当地已转移 1000 多人，现场仍有二次爆炸风险。"),
    ("赵丽颖 一级演员", "赵丽颖 12 月 24 日获评艺术系列正高级职称（一级演员），并受聘为中国视协演员工作委员会副会长。"),
    ("二手车商：燃油车客户都去买新能源了", "杭州二手车市场豪华燃油车价格大幅下跌，有车商称卖一台库里南亏 90 万元。"),
    ("入冬后苹果手机也开始怕冷了", "杭州有用户反映 iPhone 16 低温下屏幕花屏、闪绿线，苹果客服称为液晶低温工作异常。"),
]
HS_TIME = "10:57"

# =====================================================================
# 本期消息来源（按板块可筛选；级别 / 机构 / 获取方式取自注册表）
# =====================================================================
USED_SRC = [
    {"name": "中国政府网", "cats": ["政治"], "items": "澜湄会议、老干部工作重要指示（12-23）"},
    {"name": "新华社", "cats": ["政治", "人文社科"], "items": "同题来源：澜湄会议、老干部工作；文物追索（学习强国/光明日报转）"},
    {"name": "财政部", "cats": ["经济"], "items": "会计数智化指导意见、金砖财金副手会议通稿（12-23）"},
    {"name": "中国人民银行", "cats": ["经济"], "items": "2026 年 11 月金融市场运行情况（12-23 18:00）"},
    {"name": "人民日报", "cats": ["人文社科"], "items": "《文物回家 文脉新辉》（12-24 第 01 版）"},
    {"name": "人民网", "cats": ["人文社科"], "items": "《福建师范大学发布新文科研究大模型》（12-24，转人民日报海外版）"},
    {"name": "学习强国", "cats": ["人文社科", "科技"], "items": "“理论与实践”12-23 篇目；AI 频道上线发布会（12-24 电）；首页同题"},
    {"name": "光明日报", "cats": ["人文社科", "科技"], "items": "文物追索报道；CNNIC 报告（7.11 亿）；微厘空间；忆阻器存算一体；海底隧道"},
    {"name": "中国社会科学网", "cats": ["人文社科"], "items": "《促进人工智能与考古学交叉融合》（12-23）"},
    {"name": "科技日报", "cats": ["科技"], "items": "HEPS 通过国家验收（12-23）；数据赋能服务业 16 项举措（12-23）"},
    {"name": "科普中国", "cats": ["科技"], "items": "HEPS 向全球开放（12-23，据新华社）"},
    {"name": "量子位", "cats": ["AI·开发"], "items": "ALC01 获 FDA IND（12-23）；FX-Bio-1215 接入玻尔平台（12-23）"},
    {"name": "WaytoAGI", "cats": ["AI·开发"], "items": "12-23 社区精选 9 篇"},
    {"name": "Cloudflare Blog", "cats": ["AI·开发"], "items": "TEPD 分离架构（12-24 04:11）"},
    {"name": "GitHub Trending", "cats": ["AI·开发"], "items": "09:48 快照，按今日新增排序 9 仓"},
    {"name": "Hacker News", "cats": ["AI·开发"], "items": "09:48 快照，窗口内热帖"},
    {"name": "百度热搜", "cats": ["热搜"], "items": "10:57 快照，TOP10"},
]
USED_SRC = [dict(u, **{k: v for k, v in smeta(u["name"]).items() if k in ("tier", "org", "label")}) for u in USED_SRC]

# =====================================================================
# 名词与要点释义（正文仅在首次出现处标记；点击标记跳转到右侧条目）
# (分组, key, 术语, 别名列表, 释义, 出处)
# =====================================================================
TERMS = [
    ("政治", "g01", "澜沧江—湄公河合作（澜湄合作）", ["澜沧江—湄公河合作"],
     "中国与柬埔寨、老挝、缅甸、泰国、越南六国共同发起的新型次区域合作机制。2014 年 11 月由中国在第 17 次中国—东盟领导人会议上提出，2016 年 3 月首次领导人会议在海南三亚举行、机制正式启动。",
     "澜湄合作中国秘书处《关于澜沧江—湄公河合作》；外交部"),
    ("政治", "g02", "“3+5 合作框架”", ["“3+5 合作框架”", "3+5 合作框架"],
     "三大支柱：政治安全、经济和可持续发展、社会人文；五个优先领域：互联互通、产能、跨境经济、水资源、农业和减贫。2018 年第二次领导人会议升级为“3+5+X”合作框架。",
     "外交部；澜湄合作中国秘书处"),
    ("经济", "g03", "会计数智化", ["会计数智化"],
     "以人工智能等现代信息技术与会计工作深度融合，推动会计工作由信息化向数字化、智能化升级。财政部财会〔2026〕19 号文提出，经过“十五五”时期努力，基本建成标准统一、安全可控、智能高效的会计数智化体系。",
     "财政部《关于加快推进会计数智化工作的指导意见》"),
    ("经济", "g04", "电子凭证会计数据标准", ["电子凭证会计数据标准", "电子凭证"],
     "财政部推动建立的电子凭证结构化数据标准体系，覆盖电子发票、财政电子票据、银行电子回单等凭证的接收、解析、报销入账与归档；文件要求持续完善标准应用指南和工具包。",
     "财政部（财会〔2026〕19 号）"),
    ("经济", "g05", "单套制（电子会计档案单套管理）", ["电子会计档案单套管理"],
     "会计档案仅以电子形式保存、不再同时保存纸质档案的管理方式。文件提出修订《会计档案管理办法》（财政部 国家档案局令第 79 号），进一步规范电子会计档案单套管理。",
     "财政部（财会〔2026〕19 号）"),
    ("经济", "g06", "DR001", ["DR001"],
     "银行间市场存款类机构间、以利率债为质押的隔夜质押式回购利率（月加权平均）。2026 年 11 月为 1.29%，环比上升 1 个基点。",
     "中国人民银行《2026 年 11 月金融市场运行情况》"),
    ("经济", "g07", "R001", ["R001"],
     "银行间市场隔夜质押式回购（全市场口径）月加权平均利率，11 月为 1.35%，环比上升 3 个基点；与 DR001 的利差常用来观察银行与非银机构间的流动性分层。",
     "同上"),
    ("经济", "g08", "同业拆借", ["同业拆借"],
     "金融机构之间以信用为基础的短期资金融通。2026 年 11 月同业拆借日均成交 3,152.7 亿元，同比减少 15.3%。",
     "同上"),
    ("经济", "g09", "10 年期国债收益率", ["10 年期国债收益率"],
     "10 年期国债的到期收益率，通常视为长期无风险利率的基准。11 月末为 1.58%；10 年期与 1 年期国债收益率利差 41 个基点，环比收窄 7 个基点。",
     "同上"),
    ("经济", "g10", "熊猫债", ["熊猫债"],
     "境外机构在中国境内债券市场发行的、以人民币计价的债券。2026 年前 11 个月累计发行 2,902.1 亿元，新增 42 家境外机构进入银行间债券市场。",
     "同上"),
    ("经济", "g11", "金砖国家财金渠道", ["金砖国家财长和央行行长会议", "财政和央行副手会议"],
     "金砖国家在财政与金融领域协调的机制，包括财长和央行行长会议、财政和央行副手会议，为领导人会晤做政策准备。2026 年主席国为印度，中国将于 2027 年接任主席国。",
     "财政部（2026-12-23 通稿）"),
    ("AI", "g12", "虚拟细胞模型", ["虚拟细胞模型"],
     "用计算模型模拟细胞在扰动下的状态变化并预测实验结果。本期“启元”模型把分子组合、剂量、操作节点与顺序、培养基条件等一并建模，用于预测干细胞定向分化过程。",
     "量子位（内容由阿里提供）"),
    ("AI", "g13", "iPSC（诱导多能干细胞）", ["iPSC"],
     "通过重编程使体细胞获得多能性、可分化为多种细胞类型的干细胞；相关技术获 2012 年诺贝尔生理学或医学奖。",
     "量子位报道；公开科学资料"),
    ("AI", "g14", "IND（新药临床试验申请）", ["IND"],
     "Investigational New Drug，向药品监管机构申请开展人体临床试验的许可。文中指美国食品药品监督管理局（FDA）的 IND 许可；获批仅代表可进入人体试验，不等于药物有效或获批上市。",
     "量子位报道"),
    ("AI", "g15", "AI for Science（AI4S）", ["AI for Science"],
     "以人工智能加速科学发现的研究范式，常见场景包括蛋白质结构预测、药物设计、材料与细胞模拟等。",
     "综合报道"),
    ("开发", "g16", "Prefill / Decode", ["prefill"],
     "大模型推理的两个阶段：prefill 一次性处理输入提示并建立 KV 缓存，计算密集；decode 逐 token 生成输出，访存密集。PD 分离即把两阶段部署在不同资源池。",
     "Cloudflare 博文"),
    ("开发", "g17", "KV cache", ["KV cache"],
     "推理时缓存的注意力键值（key/value）中间表示，decode 阶段直接复用、避免重复计算；占用显存。",
     "Cloudflare 博文"),
    ("开发", "g18", "Tokenizer（分词器）", ["tokenizer"],
     "把文本切分为 token 并映射为数字 ID 的组件，通常运行在 CPU 上；请求量大时会成为排队瓶颈。",
     "Cloudflare 博文"),
    ("开发", "g19", "视觉编码器（Vision encoder）", ["视觉编码器"],
     "把图像转换为与文本 token 同维度嵌入向量的模型组件，运行在 GPU 上，会与语言模型争用显存。",
     "Cloudflare 博文"),
    ("开发", "g20", "TEPD 分离", ["TEPD 分离"],
     "tokenize-encode-prefill-decode disaggregation：Cloudflare 提出的服务架构，把分词、视觉编码、prefill、decode 四个阶段拆为独立可扩展的服务。",
     "Cloudflare 博文"),
    ("开发", "g21", "TTFT", ["TTFT"],
     "time to first token，从请求发出到收到第一个输出 token 的时间；Cloudflare 称生产环境 p95 TTFT 降低 51.9%。",
     "Cloudflare 博文"),
    ("人文社科", "g22", "流失文物追索返还", ["流失文物追索返还"],
     "对因战争劫掠、盗掘、非法交易等流失境外的中国文物，依据国际公约、双边协定与国内法开展的调查、协商、追索与返还工作。2024 年修订的文物保护法首次写入相关条款；“十五五”规划纲要明确“深化文物追索返还国际合作”。",
     "人民日报 2026-12-24 第 01 版；新华社"),
    ("人文社科", "g23", "《敦煌宣言》与《青岛建议书》", ["敦煌宣言"],
     "2014 年中国主导发布的《关于保护和返还非法出境的被盗掘文化财产的敦煌宣言》；2024 年中国联合 18 个文物原属国发布《关于保护和返还殖民背景下流失或通过其他非正义、非道德方式获取之文物的青岛建议书》。两者是中国为完善流失文物追索返还国际规则提供的公共产品。",
     "人民日报 2026-12-24 第 01 版"),
    ("人文社科", "g24", "子弹库战国帛书《五行令》《攻守占》", ["子弹库战国帛书", "子弹库帛书", "子弹库"],
     "1942 年长沙子弹库楚墓出土的战国帛书，是迄今发现的中国最早的帛书；1946 年非法流失美国，2025 年 5 月由中国依据溯源与流转研究形成的证据链追索回国。",
     "人民日报 2026-12-24；新华社"),
    ("人文社科", "g25", "人工智能考古", ["人工智能与考古学", "人工智能考古"],
     "用机器学习、计算机视觉、自然语言处理等方法处理考古资料的研究方向；学界强调以考古学问题为出发点，坚持研究的可重复性与考古论证的可检验性。",
     "中国社会科学报 2026-12-23"),
    ("人文社科", "g26", "新文科", ["新文科"],
     "相对传统文科的学科建设方向，强调人文社科与新一轮科技革命、产业变革交叉融合，以及人工智能等数智技术对人文研究的赋能；与“新工科、新医科、新农科”并列为高等教育学科建设布局。",
     "教育部相关表述；人民网 2026-12-24"),
    ("科技", "g27", "高能同步辐射光源（HEPS）", ["高能同步辐射光源"],
     "国家重大科技基础设施，我国首个高能量同步辐射光源、亚洲首个第四代同步辐射光源，由中国科学院高能物理研究所建设，位于北京怀柔科学城；2026 年 12 月 23 日通过国家验收并面向全球开放共享。",
     "科技日报 2026-12-23；光明日报 2026-12-24"),
    ("科技", "g28", "第四代同步辐射光源", ["第四代同步辐射光源"],
     "以极低发射度、高亮度为核心特征的新一代同步辐射光源。验收委员会认为 HEPS 综合性能达到国际同类装置领先水平，是全球实测亮度最高的同步辐射光源。",
     "科技日报；光明日报"),
    ("科技", "g29", "发射度", ["发射度"],
     "描述电子束集中程度的物理量，数值越低束流越紧凑、发出的光越亮越集中。HEPS 设计发射度不超过 60 皮米·弧度；第四代与第三代光源的根本区别，是发射度从几千降到几十皮米·弧度量级。",
     "科技日报 2026-12-23"),
    ("科技", "g30", "生成式人工智能用户规模", ["生成式人工智能用户规模"],
     "CNNIC 第 58 次《中国互联网络发展状况统计报告》（2026-12-23 发布）口径：截至 2026 年 9 月，我国生成式人工智能用户规模达 7.11 亿人，普及率 50.6%。",
     "光明日报 2026-12-24；CNNIC"),
    ("科技", "g31", "创新联合体", ["创新联合体"],
     "由行业龙头企业、高校、科研院所等共同组建的协同创新组织，围绕关键核心技术开展联合攻关。《关于开展数据赋能服务业扩能提质行动的通知》鼓励国家实验室、企业、科研院所等组建创新联合体，开展关键数智技术攻关。",
     "科技日报 2026-12-23"),
]

TERM_BY_KEY = {t[1]: t for t in TERMS}
ALIAS2KEY = {}
for _g, _k, _term, _aliases, _d, _s in TERMS:
    for _a in _aliases:
        ALIAS2KEY[_a.lower()] = _k


def _alias_pat(a):
    pre = r"(?<![A-Za-z0-9])" if re.match(r"[A-Za-z0-9]", a) else ""
    post = r"(?![A-Za-z0-9])" if re.search(r"[A-Za-z0-9]$", a) else ""
    return pre + re.escape(a) + post


_ALL_ALIASES = sorted(ALIAS2KEY.keys(), key=len, reverse=True)
TERM_RE = re.compile("|".join(_alias_pat(a) for a in _ALL_ALIASES), re.IGNORECASE)
_USED = set()


def annotate(text):
    """对正文文本做术语标注：每个术语只在其首次出现处包裹一次跳转标记。"""
    if not text:
        return ""
    out, pos = [], 0
    while True:
        hit = None
        for m in TERM_RE.finditer(text, pos):
            key = ALIAS2KEY.get(m.group(0).lower())
            if key and key not in _USED:
                hit = (m, key)
                break
        if not hit:
            break
        m, key = hit
        out.append(E(text[pos:m.start()]))
        out.append(f'<a class="term" href="#{key}" data-g="{key}" title="查看释义：{E(TERM_BY_KEY[key][2])}">{E(m.group(0))}</a>')
        _USED.add(key)
        pos = m.end()
    out.append(E(text[pos:]))
    return "".join(out)


# =====================================================================
# CSS
# =====================================================================
CSS = r"""
:root{
  --paper:#f6f2e9; --paper-2:#efe9dc; --card:#fffdf8; --ink:#16212b; --ink-2:#34414d;
  --muted:#68727c; --line:#d8d0bf; --line-2:#e7e0d2;
  --red:#b0432b; --red-2:#8f321f; --teal:#0f5c63; --teal-2:#0a4449;
  --gold:#a9792f; --green:#2f6b4f; --amber:#a25a16; --purple:#6a4a7f; --blue:#1d5c88;
  --shadow:0 14px 34px rgba(22,33,43,.08);
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;color:var(--ink);background:
  radial-gradient(circle at 10% 0%,rgba(176,67,43,.06),transparent 26rem),
  radial-gradient(circle at 100% 18%,rgba(15,92,99,.06),transparent 30rem),var(--paper);
  font-family:"Noto Sans SC","Source Han Sans SC","Microsoft YaHei","PingFang SC",system-ui,sans-serif;
  font-size:15px;line-height:1.78;-webkit-font-smoothing:antialiased}
a{color:var(--teal-2);text-decoration:none;border-bottom:1px solid rgba(15,92,99,.28);word-break:break-word}
a:hover{color:var(--red);border-bottom-color:rgba(176,67,43,.5)}
.topbar{max-width:1560px;margin:0 auto;padding:18px 26px 0;display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.topbar .brand{display:flex;align-items:center;gap:10px;margin-right:auto}
.brand-mark{width:34px;height:34px;background:var(--ink);color:var(--paper);display:grid;place-items:center;font-family:Georgia,serif;font-weight:700;font-size:15px}
.brand b{font-size:13px;letter-spacing:.12em;display:block;line-height:1.3}
.brand span{font-size:10.5px;color:var(--muted);letter-spacing:.08em;display:block}
.btn{border:1px solid var(--line);background:var(--card);color:var(--ink);font:inherit;font-size:12.5px;padding:7px 13px;cursor:pointer;letter-spacing:.03em}
.btn:hover{border-color:var(--ink);color:var(--red)}
.btn.primary{background:var(--ink);color:var(--paper);border-color:var(--ink)}
.btn.primary:hover{background:var(--red-2);color:#fff;border-color:var(--red-2)}
.wrap{max-width:1560px;margin:0 auto;padding:18px 26px 56px;display:grid;grid-template-columns:224px minmax(0,1fr) 336px;gap:26px;align-items:start}
.sheet{background:var(--card);border:1px solid var(--line);box-shadow:var(--shadow);padding:42px 52px 36px;position:relative;min-width:0}
.kicker{font-family:Georgia,serif;font-size:11px;letter-spacing:.18em;color:var(--gold);text-transform:uppercase}
.masthead{border-bottom:2px solid var(--ink);padding-bottom:18px;margin-bottom:16px}
.masthead h1{font-size:40px;line-height:1.2;margin:8px 0 6px;letter-spacing:.06em}
.masthead .dateline{display:flex;flex-wrap:wrap;gap:8px 18px;align-items:baseline;color:var(--ink-2);font-size:13.5px}
.masthead .dateline b{font-size:15px;letter-spacing:.02em}
.meta-strip{display:flex;flex-wrap:wrap;gap:7px;margin:14px 0 0}
.pill{font-size:11.5px;color:var(--ink-2);border:1px solid var(--line);background:var(--paper);padding:3px 9px;line-height:1.5}
.pill b{color:var(--ink)}

/* ---------- 左侧目录栏 ---------- */
.toc-col{position:sticky;top:18px;display:flex;flex-direction:column;gap:12px;max-height:calc(100vh - 36px);overflow-y:auto;padding-right:2px;scrollbar-width:thin;min-width:0}
.toc-head{background:var(--ink);color:var(--paper);padding:13px 15px 11px}
.toc-head .kicker{color:var(--gold)}
.toc-head h2{margin:3px 0 0;font-size:18px;letter-spacing:.12em;line-height:1.3}
.toc-head p{margin:3px 0 0;font-size:10.5px;line-height:1.6;color:#cfc8b8}
.filter-block{background:var(--card);border:1px solid var(--line);padding:11px 12px 10px;box-shadow:0 6px 16px rgba(22,33,43,.05)}
.fb-title{font-size:11px;letter-spacing:.14em;color:var(--red-2);font-weight:700;margin-bottom:7px;display:flex;align-items:center;gap:6px}
.fb-title::before{content:"";width:6px;height:6px;background:var(--red);display:inline-block}
.fbtns{display:flex;flex-wrap:wrap;gap:5px}
.fbtn{border:1px solid var(--line);background:var(--paper);color:var(--ink-2);font:inherit;font-size:11.8px;padding:3px 9px;cursor:pointer;line-height:1.65;letter-spacing:.02em}
.fbtn:hover{border-color:var(--ink);color:var(--red)}
.fbtn.active{background:var(--ink);color:var(--paper);border-color:var(--ink)}
.fbtn:focus-visible{outline:2px solid var(--gold);outline-offset:1px}
.fstatus{font-size:11px;color:var(--muted);margin-top:7px;line-height:1.55}
.toc{list-style:none;margin:0;padding:11px 12px 8px;background:var(--card);border:1px solid var(--line);box-shadow:0 6px 16px rgba(22,33,43,.05)}
.toc li{border-top:1px dashed var(--line-2)}
.toc li:first-child{border-top:0}
.toc li[hidden]{display:none}
.toc a{display:flex;align-items:baseline;gap:8px;padding:7px 2px 7px 10px;border-bottom:0;border-left:2px solid transparent;color:var(--muted);font-size:12.8px;line-height:1.45}
.toc a:hover{color:var(--ink);border-left-color:var(--line);border-bottom:0}
.toc a .t-num{font-family:Georgia,serif;font-size:11px;color:var(--gold);min-width:18px}
.toc a .t-name{flex:1;letter-spacing:.04em}
.toc a .t-cnt{font-size:10.5px;color:var(--muted);font-family:Georgia,serif}
.toc a.active{color:var(--ink);font-weight:700;border-left-color:var(--red);background:rgba(176,67,43,.06)}
.toc a.active .t-cnt{color:var(--red-2)}

.sec{margin-top:34px;scroll-margin-top:16px}
.sec[hidden]{display:none}
.sec-head{display:flex;align-items:baseline;gap:11px;border-bottom:1px solid var(--ink);padding-bottom:7px}
.sec-num{font-family:Georgia,serif;font-size:25px;color:var(--gold);line-height:1}
.sec-head h2{margin:0;font-size:21px;letter-spacing:.06em;line-height:1.2}
.sec-src{display:flex;flex-wrap:wrap;align-items:center;gap:5px;margin:8px 0 0;font-size:11.5px;color:var(--muted)}
.sec-src .s-label{letter-spacing:.05em}
.sec-note{font-size:12.5px;color:var(--muted);margin:9px 0 0}
.schip{display:inline-flex;align-items:center;border:1px solid var(--line);background:var(--paper);padding:0 6px;line-height:1.8;color:var(--ink-2);font-size:11.5px}
.tb{display:inline-block;font:700 9.5px/1.55 Georgia,serif;padding:0 4px;margin-left:4px;color:#fff;letter-spacing:.02em;vertical-align:1px;font-style:normal}
.tb-S{background:var(--red)} .tb-A{background:var(--teal)} .tb-B{background:#8a6a1f} .tb-C{background:#6f767d}
.card{border:1px solid var(--line);border-left:3px solid var(--teal);background:#fffefb;padding:18px 22px 14px;margin:14px 0 0}
.card.watch{border-left-color:var(--amber);background:#fdf8ef}
.tags{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-bottom:9px}
.tag{font-size:11px;letter-spacing:.04em;padding:2px 8px;line-height:1.6;border:1px solid transparent}
.tag.cat{background:var(--teal);color:#fff}
.tag.cat.cat-hum{background:var(--purple)}
.tag.cat.cat-sci{background:var(--blue)}
.tag.cat.cat-hot{background:var(--amber)}
.tag.kind{background:var(--paper);color:var(--ink-2);border-color:var(--line)}
.card h3{margin:2px 0 5px;font-size:19px;line-height:1.5;letter-spacing:.01em}
.meta{font-size:12.5px;color:var(--muted);margin-bottom:9px}
.summary{margin:0 0 4px;font-size:15px;color:var(--ink-2)}
.signal{margin-top:10px;border-left:3px solid var(--red);background:#fdf3ef;padding:8px 13px 7px}
.signal .blk-h{font-size:11px;letter-spacing:.16em;color:var(--red-2);font-weight:700;margin-bottom:2px}
.signal ul{margin:0;padding-left:16px}
.signal li{font-size:13.2px;color:var(--ink-2);margin:3px 0;line-height:1.68}
.ext{margin-top:8px;border:1px solid var(--line-2);background:#faf7ef;padding:9px 13px 8px}
.ext .blk-h{font-size:11px;letter-spacing:.12em;color:var(--teal-2);font-weight:700;margin-bottom:3px}
.ext-row{display:grid;grid-template-columns:62px minmax(0,1fr);gap:9px;padding:3px 0;border-top:1px dashed var(--line-2)}
.ext-row:first-of-type{border-top:0}
.ek{font-size:11.5px;font-weight:700;color:var(--teal-2);line-height:1.88;white-space:nowrap}
.ev{font-size:13px;color:var(--ink-2);line-height:1.68}
.ext-links{font-size:11.5px;color:var(--muted);margin-top:5px;padding-top:5px;border-top:1px dashed var(--line-2);line-height:1.7;overflow-wrap:anywhere}
.src{font-size:12px;color:var(--muted);display:flex;flex-wrap:wrap;gap:4px 10px;align-items:center;margin-top:10px;border-top:1px dashed var(--line-2);padding-top:9px;line-height:1.7}
.src b{color:var(--ink);font-weight:700}
.src .src-org{color:var(--muted);font-size:11px;margin-left:5px}
.src-more{color:var(--muted)}
.brief{border:1px solid var(--line-2);background:#faf7ef;padding:13px 16px 10px;margin-top:12px;font-size:13.5px}
.brief .b-top{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;margin-bottom:4px}
.brief .b-tag{font-size:10.5px;letter-spacing:.06em;color:var(--muted);border:1px solid var(--line);padding:0 6px;line-height:1.75}
.brief .b-top b{font-size:15px;line-height:1.55}
.brief .b-text{margin:3px 0 4px;color:var(--ink-2);font-size:14px;line-height:1.72}
.brief .b-meta{font-size:12px;color:var(--muted);margin-top:10px;border-top:1px dashed var(--line-2);padding-top:8px}
.data-strip{margin-top:14px;border:1px solid var(--line);background:#fbf8f0;padding:14px 18px 12px}
.data-strip .d-head{display:flex;flex-wrap:wrap;gap:4px 12px;align-items:baseline;margin-bottom:8px}
.data-strip .d-head b{font-size:14px}
.data-strip .d-head span{font-size:12px;color:var(--muted)}
.data-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:6px 0 10px}
.stat{border-top:2px solid var(--teal);padding-top:6px}
.stat .n{font-family:Georgia,serif;font-size:22px;line-height:1.2;color:var(--teal-2)}
.stat .l{font-size:12px;color:var(--ink-2);line-height:1.55}
.d-line{font-size:13.5px;color:var(--ink-2);margin:0}
.d-note{font-size:12px;color:var(--muted);margin:9px 0 0;border-top:1px dashed var(--line-2);padding-top:7px}
.mini{margin-top:16px}
.mini .mini-label{font-size:11px;letter-spacing:.1em;color:var(--muted);margin:0 0 2px}
.mini-item{padding:11px 0 9px;border-top:1px dashed var(--line)}
.mini-item:last-child{border-bottom:1px dashed var(--line)}
.mini-item .m-top{display:flex;flex-wrap:wrap;gap:6px 8px;align-items:center;margin-bottom:2px}
.mini-item .m-tag{font-size:10.5px;letter-spacing:.04em;color:#7a571d;background:rgba(169,121,47,.13);padding:1px 7px}
.mini-item b{font-size:14.5px;font-weight:700}
.mini-item p{margin:3px 0 4px;font-size:13.5px;color:var(--ink-2)}
.mini-item .m-meta{font-size:11.5px;color:var(--muted)}
.table-wrap{overflow-x:auto;border:1px solid var(--line);margin:9px 0 4px;background:#fffefb}
table{border-collapse:collapse;width:100%;font-size:12.5px;line-height:1.65}
th{background:var(--paper-2);text-align:left;font-weight:700;color:var(--ink);padding:7px 10px;border-bottom:1px solid var(--line);white-space:nowrap;letter-spacing:.02em}
td{padding:7px 10px;border-bottom:1px solid var(--line-2);vertical-align:top;color:var(--ink-2)}
tr:last-child td{border-bottom:0}
td.num{font-family:Georgia,serif;color:var(--ink);white-space:nowrap}
td b{color:var(--ink)}
.table-note{font-size:11.5px;color:var(--muted);margin:4px 0 0}
.trend-list{margin:8px 0 2px;border:1px solid var(--line);background:#fffefb}
.trend-item{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 10px;padding:10px 14px 9px;border-top:1px dashed var(--line-2)}
.trend-item:first-child{border-top:0}
.ti-rank{font-family:Georgia,serif;font-size:11.5px;color:var(--gold);min-width:20px}
.ti-repo{font-family:Consolas,"Courier New",monospace;line-height:1.55;min-width:0}
.r-owner{display:inline;font-size:12px;color:var(--muted);word-break:normal}
.r-name{display:inline;font-size:13px;font-weight:700;color:var(--ink);word-break:break-all}
.ti-lang{font-size:10.5px;color:var(--muted);border:1px solid var(--line);background:var(--paper);padding:0 6px;line-height:1.7;white-space:nowrap}
.ti-meta{font-size:11.5px;color:var(--muted);white-space:nowrap;margin-left:auto;font-family:Georgia,serif}
.ti-meta b{color:var(--ink)}
.ti-delta{color:var(--red);font-weight:700}
.ti-desc{flex:1 1 100%;margin:3px 0 0 30px;font-size:13px;color:var(--ink-2);line-height:1.62}
.hot-table{table-layout:fixed}
.hot-table th,.hot-table td{font-size:12.5px;padding:7px 10px;line-height:1.65;word-break:break-word}
.hot-table th:nth-child(1){width:32%}
.hot-table th:nth-child(2){width:68%}
.hot-table td:first-child{font-weight:700;color:var(--ink)}
.footer{margin-top:34px;border-top:2px solid var(--ink);padding-top:14px}
.colophon{font-size:11px;color:var(--muted);margin-top:2px;display:flex;flex-wrap:wrap;gap:4px 14px;justify-content:space-between}
.glossary-col{position:sticky;top:18px;display:flex;flex-direction:column;gap:12px;max-height:calc(100vh - 36px);overflow-y:auto;padding-right:3px;scrollbar-width:thin;min-width:0}
.g-head{background:var(--ink);color:var(--paper);padding:14px 16px 12px}
.g-head .kicker{color:var(--gold)}
.g-head h2{margin:4px 0 4px;font-size:19px;letter-spacing:.06em;line-height:1.3}
.g-head p{margin:0;font-size:11.5px;line-height:1.65;color:#d8d3c8}
.gbox{background:var(--card);border:1px solid var(--line);padding:11px 14px 6px;box-shadow:0 6px 16px rgba(22,33,43,.05)}
.gbox h3{margin:0 0 2px;font-size:11.5px;letter-spacing:.14em;color:var(--red-2);display:flex;align-items:center;gap:6px;padding-bottom:6px;border-bottom:1px solid var(--line-2)}
.gbox h3::before{content:"";width:6px;height:6px;background:var(--red);display:inline-block}
.gitem{padding:7px 0 6px 7px;border-top:1px dashed var(--line-2);border-left:2px solid transparent;scroll-margin-top:18px}
.gitem:first-of-type{border-top:0}
.gitem.flash{border-left-color:var(--red);animation:gflash 2.2s ease-out;background:rgba(169,121,47,.16);box-shadow:inset 0 0 0 1px rgba(176,67,43,.28)}
@keyframes gflash{0%{background:rgba(176,67,43,.30)}100%{background:rgba(169,121,47,.12)}}
.g-term{font-size:13px;font-weight:700;color:var(--ink);line-height:1.55;letter-spacing:.01em}
.g-def{font-size:12.2px;color:var(--ink-2);line-height:1.68;margin-top:2px}
.g-src{font-size:10.8px;color:var(--muted);margin-top:2px;line-height:1.55}
.print-gloss{display:none}

/* ---------- 手机端术语释义弹窗 ---------- */
.term-pop{position:fixed;inset:0;z-index:200;display:flex;align-items:center;justify-content:center;padding:16px;padding-bottom:calc(16px + env(safe-area-inset-bottom,0px))}
.term-pop[hidden]{display:none}
.tp-backdrop{position:absolute;inset:0;background:rgba(22,33,43,.46);-webkit-backdrop-filter:blur(2px);backdrop-filter:blur(2px)}
.tp-box{position:relative;width:min(460px,100%);max-height:calc(100vh - 32px);max-height:calc(100dvh - 32px);overflow-y:auto;overscroll-behavior:contain;background:var(--card);border:1px solid var(--line);border-top:3px solid var(--red);box-shadow:0 22px 60px rgba(22,33,43,.30);padding:18px 20px 16px;animation:tpIn .18s ease-out}
.tp-close{position:absolute;top:8px;right:8px;width:32px;height:32px;border:1px solid var(--line);background:var(--paper);color:var(--ink-2);font:700 20px/1 Georgia,serif;cursor:pointer;display:grid;place-items:center;padding:0}
.tp-close:hover{border-color:var(--ink);color:var(--red)}
.tp-close:focus-visible{outline:2px solid var(--gold);outline-offset:1px}
.tp-cat{font-size:11px;letter-spacing:.12em;color:var(--gold);font-weight:700;padding-right:38px;line-height:1.6}
.tp-term{margin:2px 0 8px;font-size:18px;line-height:1.5;letter-spacing:.01em;padding-right:32px;color:var(--ink);overflow-wrap:anywhere}
.tp-def{margin:0;font-size:14px;line-height:1.78;color:var(--ink-2);overflow-wrap:anywhere}
.tp-src{margin:10px 0 0;padding-top:8px;border-top:1px dashed var(--line-2);font-size:12px;line-height:1.65;color:var(--muted);overflow-wrap:anywhere}
body.pop-open{overflow:hidden}
@keyframes tpIn{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){.tp-box{animation:none}.gitem.flash{animation:none}}

/* ---------- 术语首次出现标记 ---------- */
a.term{color:inherit;font-weight:600;border-bottom:1.5px solid var(--gold);background:linear-gradient(180deg,transparent 62%,rgba(169,121,47,.24) 62%);padding:0 1px;cursor:pointer;text-decoration:none}
a.term:hover{color:var(--red-2);border-bottom-color:var(--red);background:rgba(176,67,43,.10)}
a.term::after{content:"*";font-size:9px;vertical-align:super;color:var(--gold);margin-left:1px;font-weight:700}
a.term:focus-visible{outline:2px solid var(--gold);outline-offset:1px}

@media (max-width:1320px){
  .wrap{grid-template-columns:minmax(0,1fr) 320px;gap:22px}
  .toc-col{grid-column:1/-1;position:static;max-height:none;overflow:visible;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.4fr);gap:10px;align-items:stretch}
  .toc-head{grid-column:1/-1;padding:11px 15px 9px;display:flex;align-items:baseline;gap:12px}
  .toc-head h2{margin:0}
  .toc{display:flex;flex-wrap:wrap;gap:0 4px;padding:7px 10px}
  .toc li{border-top:0;width:auto}
  .toc a{padding:5px 9px;border-left:0;border-bottom:2px solid transparent}
  .toc a.active{border-left:0;border-bottom-color:var(--red)}
}
@media (max-width:1040px){
  .wrap{grid-template-columns:minmax(0,1fr)}
  .toc-col{grid-template-columns:minmax(0,1fr);}
  .glossary-col{position:static;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);max-height:none;overflow:visible;gap:12px}
  .g-head{grid-column:1/-1}
}
@media (max-width:720px){
  .topbar{padding:12px 12px 0;gap:8px}
  .topbar .brand{flex:1 1 100%;margin-right:0}
  .topbar .btn{flex:1 1 0;min-height:36px;padding:7px 8px;font-size:12px}
  .wrap{padding:12px 10px 36px;gap:16px;grid-template-columns:minmax(0,1fr)}
  .sheet{padding:20px 13px 20px;overflow-wrap:break-word}
  .masthead{padding-bottom:14px;margin-bottom:12px}
  .masthead h1{font-size:28px;letter-spacing:.04em}
  .masthead .dateline{gap:4px 12px;font-size:12.5px}
  .masthead .dateline b{font-size:14px}
  .meta-strip{gap:6px;margin-top:11px}
  .pill{font-size:11px;padding:2px 8px}
  .toc-col{gap:9px}
  .toc-head{padding:10px 12px 8px;gap:9px}
  .toc-head h2{font-size:16px}
  .toc-head p{font-size:10px}
  .toc{padding:6px 8px;gap:0 2px}
  .toc a{font-size:12px;padding:6px 8px;gap:5px}
  .toc a .t-num{min-width:14px;font-size:10px}
  .toc a .t-cnt{font-size:10px}
  .filter-block{padding:9px 10px 8px}
  .fbtn{font-size:11.5px;padding:5px 10px}
  .fstatus{font-size:10.5px}
  .sec{margin-top:26px}
  .sec-num{font-size:22px}
  .sec-head{gap:8px;padding-bottom:6px}
  .sec-head h2{font-size:19px;letter-spacing:.04em}
  .sec-src{font-size:11px;gap:4px}
  .schip{font-size:11px}
  .card{padding:14px 13px 12px;margin-top:12px}
  .card h3{font-size:17px;line-height:1.5}
  .meta{font-size:12px}
  .summary{font-size:14.5px;line-height:1.75}
  .signal{padding:8px 10px 7px}
  .signal li{font-size:13px;line-height:1.7}
  .ext{padding:8px 10px 7px}
  .ev{font-size:13px}
  .src{font-size:11.5px;gap:3px 8px}
  .brief{padding:12px 12px 10px}
  .brief .b-top b{font-size:14.5px}
  .brief .b-text{font-size:13.5px}
  .data-strip{padding:12px 12px 10px}
  .data-grid{gap:10px}
  .stat .n{font-size:20px}
  .d-line{font-size:13px}
  .d-note{font-size:11.5px}
  .mini{margin-top:14px}
  .mini-item b{font-size:14px}
  .mini-item p{font-size:13px}
  .glossary-col{grid-template-columns:minmax(0,1fr);gap:10px}
  .g-head{padding:12px 14px 10px}
  .g-head h2{font-size:17px}
  .gbox{padding:10px 12px 5px}
  .g-def{font-size:12.5px}
  .ext-row{grid-template-columns:1fr;gap:0}
  .ek{padding-top:2px}
  .stack-table{display:block;width:100%;min-width:0}
  .stack-table thead{display:none}
  .stack-table tbody{display:block}
  .stack-table tr{display:block;border-bottom:1px solid var(--line);padding:8px 0}
  .stack-table tr:last-child{border-bottom:0}
  .stack-table td{display:block;border:0;padding:3px 4px;width:auto!important;white-space:normal;word-break:break-word}
  .stack-table td::before{content:attr(data-label);display:block;min-width:0;color:var(--muted);font-size:10.5px;letter-spacing:.06em;line-height:1.6;margin-bottom:1px}
  .card.watch{padding:12px 10px 10px}
  .card.watch .table-wrap{border:0;margin:0;background:transparent}
  .hot-table.stack-table tr{padding:9px 0}
  .hot-table.stack-table td{font-size:12.8px;line-height:1.7}
  .hot-table.stack-table td:first-child{font-size:13.5px}
  .trend-item{padding:9px 10px 8px;gap:2px 7px}
  .ti-desc{margin-left:0}
  .ti-meta{margin-left:0;flex:1 1 100%;white-space:normal}
  .footer{margin-top:26px;padding-top:12px}
  .colophon{font-size:10.5px;gap:2px 10px;justify-content:flex-start}
  .term-pop{padding:12px}
  .tp-box{padding:16px 15px 14px;max-height:calc(100vh - 24px);max-height:calc(100dvh - 24px)}
  .tp-term{font-size:16.5px;padding-right:30px}
  .tp-def{font-size:13.8px;line-height:1.75}
}
@media print{
  body{background:#fff;font-size:10.5pt}
  .topbar,.toc-col,.glossary-col,.term-pop{display:none!important}
  .wrap{display:block;max-width:none;padding:0}
  .sheet{border:0;box-shadow:none;padding:0}
  .sec[hidden]{display:block!important}
  a{color:inherit;border-bottom:0}
  a.term{border-bottom:1px solid #8a6a1f;background:transparent}
  .card,.brief,.data-strip,.mini-item{break-inside:avoid}
  .card.watch{break-inside:auto}
  .trend-list,.hot-table{break-inside:auto}
  .trend-item,.hot-table tr{break-inside:avoid}
  .trend-item{padding:5px 8px}
  .hot-table th,.hot-table td{font-size:9.5px;padding:4px 5px}
  .sec-head,.sec-src,.sec-note,.mini .mini-label,.card h3,.b-top,.ext .blk-h,.signal .blk-h{break-after:avoid}
  .footer{break-inside:avoid}
  .table-wrap{overflow:visible}
  .print-gloss{display:block;margin-top:26px;border-top:2px solid var(--ink);padding-top:12px;break-before:auto}
  .print-gloss h2{font-size:15px;letter-spacing:.06em;margin:0 0 8px}
  .print-gloss .gbox{box-shadow:none;margin-bottom:10px;break-inside:auto}
  .print-gloss .gitem{break-inside:avoid}
}
"""

JS = r"""
(function(){
  var p=document.getElementById('btn-print');
  if(p){p.addEventListener('click',function(){window.print();});}
  var c=document.getElementById('btn-copy');
  function fallback(txt,btn){
    var ta=document.createElement('textarea');ta.value=txt;ta.style.position='fixed';ta.style.left='-9999px';
    document.body.appendChild(ta);ta.select();try{document.execCommand('copy');btn.textContent='已复制正文';}catch(e){btn.textContent='复制失败';}
    document.body.removeChild(ta);setTimeout(function(){btn.textContent='复制正文';},1600);
  }
  if(c){c.addEventListener('click',function(){
    var el=document.querySelector('.sheet');
    var txt=el?el.innerText:'';
    if(navigator.clipboard&&navigator.clipboard.writeText){
      navigator.clipboard.writeText(txt).then(function(){
        var o='复制正文';c.textContent='已复制正文';setTimeout(function(){c.textContent=o;},1600);
      },function(){fallback(txt,c);});
    }else{fallback(txt,c);}
  });}

  /* ---------- 板块筛选：目录 / 正文联动 ---------- */
  var fbtns=[].slice.call(document.querySelectorAll('.fbtn'));
  var secs=[].slice.call(document.querySelectorAll('section.sec[data-cat]'));
  var tocItems=[].slice.call(document.querySelectorAll('.toc li[data-cat]'));
  var status=document.getElementById('fstatus');
  var CAT_WORD={'政治':'政治','经济':'经济','AI·开发':'AI·开发','人文社科':'人文社科','科技':'科技','热搜':'热搜'};
  function applyFilter(f){
    fbtns.forEach(function(b){
      var on=b.getAttribute('data-filter')===f;
      b.classList.toggle('active',on);
      b.setAttribute('aria-pressed',on?'true':'false');
    });
    var shown=0;
    secs.forEach(function(s){
      var show=(f==='all'||s.getAttribute('data-cat')===f);
      s.hidden=!show; if(show){shown++;}
    });
    tocItems.forEach(function(li){
      var cat=li.getAttribute('data-cat');
      li.hidden=!(f==='all'||cat===f);
    });
    if(status){status.textContent=(f==='all')?'显示全部 '+shown+' 个板块':('仅显示「'+(CAT_WORD[f]||f)+'」板块 · 点“全部”恢复');}
    var act=document.querySelector('.toc a.active');
    if(act){var li=act.parentNode;if(li&&li.hidden){links.forEach(function(a){a.classList.remove('active');});}}
  }
  fbtns.forEach(function(b){b.addEventListener('click',function(){applyFilter(b.getAttribute('data-filter'));});});

  /* ---------- 目录与滚动高亮 ---------- */
  var links=[].slice.call(document.querySelectorAll('.toc a'));
  function setActive(id){links.forEach(function(a){a.classList.toggle('active',a.getAttribute('href')==='#'+id);});}
  links.forEach(function(a){
    a.addEventListener('click',function(){
      var id=a.getAttribute('href').slice(1);
      var target=document.getElementById(id);
      if(target&&target.hidden){applyFilter('all');}
    });
  });
  if('IntersectionObserver' in window){
    var obs=new IntersectionObserver(function(entries){
      entries.forEach(function(e){ if(e.isIntersecting&&!e.target.hidden){setActive(e.target.id);} });
    },{rootMargin:'-8% 0px -78% 0px',threshold:0});
    document.querySelectorAll('section.sec[id]').forEach(function(s){obs.observe(s);});
  }
  setActive('pol');

  /* ---------- 术语标记：桌面端定位右栏；手机端弹出释义浮层 ---------- */
  var glinks=[].slice.call(document.querySelectorAll('a.term[data-g]'));
  var flashTimer=null, flashEl=null;
  var pop=document.getElementById('term-pop');
  var tpCat=document.getElementById('tp-cat'), tpTerm=document.getElementById('tp-term');
  var tpDef=document.getElementById('tp-def'), tpSrc=document.getElementById('tp-src');
  var mqSmall=window.matchMedia?window.matchMedia('(max-width:720px)'):null;
  function isMobile(){return mqSmall?mqSmall.matches:(window.innerWidth<=720);}
  function jump(g){
    var el=document.querySelector('.glossary-col .gitem[data-g="'+g+'"]');
    if(!el){return;}
    if(flashEl){flashEl.classList.remove('flash');}
    el.classList.add('flash'); flashEl=el;
    var box=el.closest?el.closest('.glossary-col'):null;
    var handled=false;
    if(box){
      var cs=window.getComputedStyle(box);
      if(/(auto|scroll)/.test(cs.overflowY)&&box.scrollHeight>box.clientHeight+2){
        var er=el.getBoundingClientRect(), br=box.getBoundingClientRect();
        var top=box.scrollTop+(er.top-br.top)-(box.clientHeight-er.height)/2;
        box.scrollTop=Math.max(0,top);
        handled=true;
      }
    }
    if(!handled){
      var r=el.getBoundingClientRect();
      var y=window.pageYOffset+r.top-(window.innerHeight-r.height)/2;
      window.scrollTo(0,Math.max(0,y));
    }
    if(flashTimer){clearTimeout(flashTimer);}
    flashTimer=setTimeout(function(){ if(flashEl){flashEl.classList.remove('flash');flashEl=null;} },2600);
  }
  var lastFocus=null;
  function openPop(g){
    var src=document.querySelector('.glossary-col .gitem[data-g="'+g+'"]');
    if(!src||!pop){jump(g);return;}
    var box=src.parentNode;
    while(box&&!(box.getAttribute&&box.getAttribute('data-cat'))){box=box.parentNode;}
    var t=src.querySelector('.g-term'), d=src.querySelector('.g-def'), sc=src.querySelector('.g-src');
    tpCat.textContent=(box&&box.getAttribute('data-cat'))||'名词释义';
    tpTerm.textContent=t?t.textContent:'';
    tpDef.textContent=d?d.textContent:'';
    tpSrc.textContent=sc?sc.textContent:'';
    lastFocus=document.activeElement;
    pop.hidden=false;
    document.body.classList.add('pop-open');
    var btn=pop.querySelector('.tp-close'); if(btn){btn.focus();}
  }
  function closePop(){
    if(!pop||pop.hidden){return;}
    pop.hidden=true;
    document.body.classList.remove('pop-open');
    if(lastFocus&&lastFocus.focus){try{lastFocus.focus();}catch(e){}}
    lastFocus=null;
  }
  if(pop){
    pop.addEventListener('click',function(ev){
      var t=ev.target;
      if(t&&t.getAttribute&&t.getAttribute('data-tp-close')){closePop();}
    });
  }
  document.addEventListener('keydown',function(ev){
    if((ev.key==='Escape'||ev.keyCode===27)&&pop&&!pop.hidden){closePop();}
  });
  if(mqSmall){
    var onMq=function(){ if(!mqSmall.matches){closePop();} };
    if(mqSmall.addEventListener){mqSmall.addEventListener('change',onMq);}else if(mqSmall.addListener){mqSmall.addListener(onMq);}
  }
  glinks.forEach(function(a){
    a.addEventListener('click',function(ev){
      ev.preventDefault();
      var g=a.getAttribute('data-g');
      if(isMobile()){openPop(g);return;}
      jump(g);
      try{ if(history.replaceState){history.replaceState(null,'','#'+g);} }catch(e){}
    });
  });
  if(location.hash&&/^#g\d+$/.test(location.hash)){
    setTimeout(function(){
      var g=location.hash.slice(1);
      if(isMobile()){openPop(g);}else{jump(g);}
    },120);
  }
})();
"""

# =====================================================================
# 渲染函数
# =====================================================================

def pill(text, cls=""):
    return f'<span class="pill {cls}">{text}</span>'


def signal_html(signals):
    if not signals:
        return ""
    lis = "".join(f"<li>{annotate(s)}</li>" for s in signals)
    return f'<div class="signal"><div class="blk-h">信号</div><ul>{lis}</ul></div>'


def ext_html(ext, links=None):
    if not ext and not links:
        return ""
    rows = "".join(
        f'<div class="ext-row"><span class="ek">{E(k)}</span><div class="ev">{annotate(v)}</div></div>'
        for k, v in ext
    )
    lk = ""
    if links:
        lk = '<div class="ext-links">参考：' + " · ".join(
            f'<a href="{E(u)}" target="_blank" rel="noopener">{E(t)}</a>' for t, u in links
        ) + "</div>"
    return f'<div class="ext"><div class="blk-h">延伸 · 关联政策 / 事件 / 背景 / 影响</div>{rows}{lk}</div>'


def src_html(c):
    m = smeta(c["src"])
    more = ""
    if c.get("more"):
        more = '<span class="src-more">同题来源：' + " · ".join(
            f'{E(n)}{tb(smeta(n)["tier"])}' for n in c["more"]
        ) + "</span>"
    return (
        f'<div class="src"><span class="src-main">来源：<b>{E(c["src"])}</b>{tb(m["tier"])}<span class="src-org">{E(m["org"])}</span></span>'
        f'{more}<a href="{E(c["url"])}" target="_blank" rel="noopener">原文链接</a><span>抓取于 2026-12-24 {E(GEN_HM)}</span></div>'
    )


def card_html(c):
    cat = c["cat"]
    cat_label = MERGED_CAT.get(cat, cat)
    return f"""
    <article class="card" id="card-{c['id']}">
      <div class="tags">
        <span class="tag cat {CAT_CLS.get(cat, '')}">{E(cat_label)}</span>
        <span class="tag kind">{E(c['kind'])}</span>
      </div>
      <h3>{annotate(c['title'])}</h3>
      <div class="meta">{E(c['meta'])}</div>
      <p class="summary">{annotate(c['summary'])}</p>
      {signal_html(c['signals'])}
      {ext_html(c['ext'], c.get('links'))}
      {src_html(c)}
    </article>"""


def brief_html(b):
    src = ""
    if b.get("src"):
        m = smeta(b["src"])
        src = f' · 来源：<b>{E(b["src"])}</b>{tb(m["tier"])}'
    return f"""
      <div class="brief">
        <div class="b-top"><span class="b-tag">{E(b['tag'])}</span><b>{annotate(b['title'])}</b></div>
        <p class="b-text">{annotate(b['text'])}</p>
        {signal_html(b['signals'])}
        {ext_html(b['ext'], b.get('links'))}
        <div class="b-meta">{E(b['meta'])}{src} · <a href="{E(b['url'])}" target="_blank" rel="noopener">原文</a></div>
      </div>"""


def pbc_html(d):
    stats = "".join(
        f'<div class="stat"><div class="n">{E(n)}</div><div class="l">{annotate(l)}</div></div>'
        for n, l in d["stats"]
    )
    m = smeta(d["src"])
    return f"""
      <div class="data-strip">
        <div class="d-head"><b>{annotate(d['title'])}</b><span>{E(d['meta'])}</span></div>
        <div class="data-grid">{stats}</div>
        <p class="d-line">{annotate(d['line'])}</p>
        {signal_html(d['signals'])}
        {ext_html(d['ext'], d.get('links'))}
        <p class="d-note">{E(d['note'])} · 来源：<b>{E(d['src'])}</b>{tb(m['tier'])} · <a href="{E(d['url'])}" target="_blank" rel="noopener">央行原文</a></p>
      </div>"""


def obs_html(items):
    out = []
    for it in items:
        src = ""
        if it.get("src"):
            src = f' · 来源：{E(it["src"])}{tb(smeta(it["src"])["tier"])}'
        out.append(f"""<div class="mini-item">
          <div class="m-top"><span class="m-tag">{E(it['tag'])}</span><b>{annotate(it['title'])}</b></div>
          {('<p>'+annotate(it['text'])+'</p>') if it['text'] else ''}
          <div class="m-meta">{E(it['meta'])}{src} · <a href="{E(it['url'])}" target="_blank" rel="noopener">来源链接</a></div>
        </div>""")
    return "".join(out)


def trend_list():
    items = []
    for i, (n, d, st, l, intro) in enumerate(TREND_ROWS, 1):
        owner, _, name = n.partition("/")
        items.append(
            f'<div class="trend-item"><span class="ti-rank">{i:02d}</span>'
            f'<span class="ti-repo"><span class="r-owner">{E(owner)}/</span><span class="r-name">{E(name)}</span></span>'
            f'<span class="ti-lang">{E(l)}</span>'
            f'<span class="ti-meta"><span class="ti-delta">{E(d)}</span> 今日 · <b>{E(st)}</b> 总星</span>'
            f'<p class="ti-desc">{E(intro)}</p></div>'
        )
    return '<div class="trend-list">' + "".join(items) + "</div>"


def hot_table():
    rows = "".join(
        f"<tr><td data-label='热搜名称'><b>{E(t)}</b></td><td data-label='热搜简要总结'>{E(st)}</td></tr>"
        for t, st in WATCH_ROWS
    )
    return f"""<div class="table-wrap"><table class="hot-table stack-table">
      <thead><tr><th>热搜名称</th><th>热搜简要总结</th></tr></thead>
      <tbody>{rows}</tbody></table></div>"""


GLOSS_GROUPS = [
    ("政治", ["政治"]),
    ("经济", ["经济"]),
    ("AI·开发", ["AI", "开发"]),
    ("人文社科", ["人文社科"]),
    ("科技", ["科技"]),
]


def glossary_inner(print_copy=False):
    out = []
    for label, cats in GLOSS_GROUPS:
        items = [t for t in TERMS if t[0] in cats]
        if not items:
            continue
        lis = "".join(
            f'<div class="gitem" data-g="{k}"{"" if print_copy else f" id=\"{k}\""}>'
            f'<div class="g-term">{E(term)}</div><div class="g-def">{E(d)}</div><div class="g-src">出处：{E(s)}</div></div>'
            for _g, k, term, _a, d, s in items
        )
        out.append(f'<section class="gbox" data-cat="{E(label)}"><h3>{E(label)} · {len(items)} 条</h3>{lis}</section>')
    return "".join(out)


# 板块元数据（目录、编号、条数）
SECTIONS = [
    ("pol", "01", "政治", "政治", 2),
    ("eco", "02", "经济", "经济", 3),
    ("aidev", "03", "AI·开发", "AI·开发", 2),
    ("hum", "04", "人文社科", "人文社科", 3),
    ("sci", "05", "科技", "科技", 4),
    ("hot", "06", "热搜", "热搜", len(WATCH_ROWS)),
]
SEC_SRC = {
    "政治": ["中国政府网", "新华社"],
    "经济": ["财政部", "中国人民银行"],
    "AI·开发": ["量子位", "WaytoAGI", "Cloudflare Blog", "GitHub Trending", "Hacker News"],
    "人文社科": ["人民日报", "光明日报", "中国社会科学网", "人民网", "学习强国"],
    "科技": ["科技日报", "光明日报", "科普中国", "学习强国"],
    "热搜": ["百度热搜"],
}


def toc_html():
    lis = []
    for sid, num, name, cat, cnt in SECTIONS:
        lis.append(
            f'<li data-cat="{E(cat)}"><a href="#{sid}"><span class="t-num">{num}</span>'
            f'<span class="t-name">{E(name)}</span><span class="t-cnt">{cnt} 条</span></a></li>'
        )
    btns = ['<button class="fbtn active" data-filter="all" aria-pressed="true">全部</button>']
    for cat in CATS:
        btns.append(f'<button class="fbtn" data-filter="{E(cat)}" aria-pressed="false">{E(cat)}</button>')
    return f"""
  <aside class="toc-col" aria-label="目录与板块筛选">
    <div class="toc-head"><h2>目录</h2><p>按板块筛选 · 点击定位</p></div>
    <div class="filter-block">
      <div class="fb-title">板块筛选</div>
      <div class="fbtns" role="group" aria-label="按板块筛选">{''.join(btns)}</div>
      <div class="fstatus" id="fstatus">显示全部 {len(SECTIONS)} 个板块</div>
    </div>
    <nav aria-label="页面目录"><ol class="toc">{''.join(lis)}</ol></nav>
  </aside>"""


def build_html():
    _USED.clear()
    gloss = glossary_inner()
    html_out = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>每日要闻 · 2026-12-24</title>
<style>{CSS}</style>
</head>
<body>
<div class="topbar">
  <div class="brand"><div class="brand-mark">闻</div><div><b>每日要闻</b><span>2026-12-24</span></div></div>
  <button class="btn" id="btn-copy">复制正文</button>
  <button class="btn primary" id="btn-print">打印 / 导出 PDF</button>
</div>
<div class="wrap">
{toc_html()}
  <main class="sheet" id="top">
    <div class="masthead">
      <h1>每日要闻</h1>
      <div class="dateline"><b>{E(ISSUE['date'])}</b><span>{E(ISSUE['no'])}</span></div>
      <div class="meta-strip">
        {pill('<b>覆盖</b> 政治 · 经济 · AI·开发 · 人文社科 · 科技 · 热搜')}
        {pill(f'<b>来源</b> {len(USED_SRC)} 个')}
        {pill(f'<b>术语</b> {len(TERMS)} 条')}
      </div>
    </div>

    <section class="sec" id="pol" data-cat="政治">
      <div class="sec-head"><span class="sec-num">01</span><h2>政治</h2></div>
      <p class="sec-src"><span class="s-label">板块来源</span>{src_chips(SEC_SRC['政治'])}</p>
      {card_html(POL_CARD)}
      {brief_html(POL_BRIEF)}
    </section>

    <section class="sec" id="eco" data-cat="经济">
      <div class="sec-head"><span class="sec-num">02</span><h2>经济</h2></div>
      <p class="sec-src"><span class="s-label">板块来源</span>{src_chips(SEC_SRC['经济'])}</p>
      {card_html(ECO_CARD)}
      {pbc_html(PBC)}
      {brief_html(BRICS)}
    </section>

    <section class="sec" id="aidev" data-cat="AI·开发">
      <div class="sec-head"><span class="sec-num">03</span><h2>AI·开发</h2></div>
      <p class="sec-src"><span class="s-label">板块来源</span>{src_chips(SEC_SRC['AI·开发'])}</p>
      {card_html(AI_CARD)}
      {card_html(DEV_CARD)}
      <div class="mini">
        <p class="mini-label">GitHub Trending · 按今日新增排序（2026-12-24 09:48 抓取）</p>
        {trend_list()}
      </div>
      <div class="mini">
        <p class="mini-label">补充观察</p>
        {obs_html(OBS_AI)}
        {obs_html([OBS_HN])}
      </div>
    </section>

    <section class="sec" id="hum" data-cat="人文社科">
      <div class="sec-head"><span class="sec-num">04</span><h2>人文社科</h2></div>
      <p class="sec-src"><span class="s-label">板块来源</span>{src_chips(SEC_SRC['人文社科'])}</p>
      {card_html(HUM_CARD)}
      {''.join(brief_html(b) for b in HUM_BRIEFS)}
      <div class="mini">
        <p class="mini-label">补充观察 · 学习强国「理论与实践」12-23 篇目</p>
        {obs_html(HUM_MINI)}
      </div>
    </section>

    <section class="sec" id="sci" data-cat="科技">
      <div class="sec-head"><span class="sec-num">05</span><h2>科技</h2></div>
      <p class="sec-src"><span class="s-label">板块来源</span>{src_chips(SEC_SRC['科技'])}</p>
      {card_html(SCI_CARD)}
      {''.join(brief_html(b) for b in SCI_BRIEFS)}
      <div class="mini">
        <p class="mini-label">补充观察</p>
        {obs_html(SCI_MINI)}
      </div>
    </section>

    <section class="sec" id="hot" data-cat="热搜">
      <div class="sec-head"><span class="sec-num">06</span><h2>热搜</h2></div>
      <p class="sec-src"><span class="s-label">板块来源</span>{src_chips(SEC_SRC['热搜'])}</p>
      <div class="card watch">
        <p class="mini-label" style="margin-bottom:4px">百度热搜榜 TOP {len(WATCH_ROWS)} · 2026-12-24 {HS_TIME} 抓取</p>
        {hot_table()}
      </div>
    </section>

    <section class="print-gloss" aria-hidden="true">
      <h2>名词与要点释义（附）</h2>
      {glossary_inner(True)}
    </section>

    <footer class="footer">
      <div class="colophon"><span>{E(ISSUE['name'])} · {E(ISSUE['no'])} · 生成于 {E(GEN)}</span></div>
    </footer>
  </main>

  <aside class="glossary-col" aria-label="名词与要点释义">
    <div class="g-head">
      <h2>名词与要点释义</h2>
      <p>共 {len(TERMS)} 条 · 点击正文术语标记可查看</p>
    </div>
    {gloss}
  </aside>
</div>
<div class="term-pop" id="term-pop" role="dialog" aria-modal="true" aria-labelledby="tp-term" hidden>
  <div class="tp-backdrop" data-tp-close="1"></div>
  <div class="tp-box" role="document">
    <button class="tp-close" type="button" data-tp-close="1" aria-label="关闭释义">&times;</button>
    <div class="tp-cat" id="tp-cat"></div>
    <h3 class="tp-term" id="tp-term"></h3>
    <p class="tp-def" id="tp-def"></p>
    <p class="tp-src" id="tp-src"></p>
  </div>
</div>
<script>{JS}</script>
</body>
</html>"""
    return html_out


# =====================================================================
# Markdown（与页面内容同步：已隐藏发布窗口 / 今日要点 / 日历 / AI 标识声明）
# =====================================================================

def _md_blocks(signals, ext, links=None):
    out = ""
    if signals:
        out += "**信号**\n\n" + "\n".join(f"- {s}" for s in signals) + "\n\n"
    if ext:
        out += "**延伸 · 关联政策 / 事件 / 背景 / 影响**\n\n" + "\n".join(f"- {k}：{v}" for k, v in ext) + "\n\n"
    if links:
        out += "参考：" + "；".join(f"[{t}]({u})" for t, u in links) + "\n\n"
    return out


def _md_src(c):
    m = smeta(c["src"])
    more = ("；同题来源：" + "、".join(f"{n}（{smeta(n)['tier']}）" for n in c["more"])) if c.get("more") else ""
    return f"**来源**：{c['src']}（{m['tier']} 级，{m['org']}）{more}"


def _md_card(c):
    return (
        f"### {c['title']}\n\n`{MERGED_CAT.get(c['cat'], c['cat'])} · {c['kind']}`\n\n"
        f"- **时间 / 来源**：{c['meta']}\n- **摘要**：{c['summary']}\n\n"
        + _md_blocks(c["signals"], c["ext"], c.get("links"))
        + f"- {_md_src(c)}\n- **原文**：[{c['src']}]({c['url']})\n\n"
    )


def _md_brief(b):
    src = f" · **来源**：{b['src']}（{smeta(b['src'])['tier']} 级）" if b.get("src") else ""
    return (
        f"### {b['title']}\n\n`{b['tag']}`\n\n"
        f"- **时间 / 来源**：{b['meta']}{src}\n- **摘要**：{b['text']}\n\n"
        + _md_blocks(b["signals"], b["ext"], b.get("links"))
        + f"- **原文**：[原文]({b['url']})\n\n"
    )


def _md_mini(items):
    return "".join(
        f"- **{it['title']}**（{it['tag']}，{it['meta']}；来源：{it['src']} {smeta(it['src'])['tier']} 级）[来源链接]({it['url']})"
        + (f"：{it['text']}" if it.get("text") else "")
        + "\n"
        for it in items
    ) + "\n"


def build_md():
    pbc = PBC
    pbc_block = (
        f"### {pbc['title']}\n\n`数据速览`\n\n"
        f"- **时间 / 来源**：{pbc['meta']} · **来源**：中国人民银行（S 级）\n"
        f"- **核心数据**：同业拆借日均成交 3,152.7 亿元（同比 -15.3%）；DR001 月加权平均 1.29%（环比 +1bp）；10 年期国债收益率 1.58%（11 月末）。\n"
        f"- **补充**：{pbc['line']}\n\n"
        + _md_blocks(pbc["signals"], pbc["ext"])
        + f"- **说明**：{pbc['note']}　[央行原文]({pbc['url']})\n\n"
    )
    trend_md = "\n".join(
        f"{i}. **{n}**（{l} · 今日 {d} · 总星 {st}）：{intro}"
        for i, (n, d, st, l, intro) in enumerate(TREND_ROWS, 1)
    )
    watch_rows = "\n".join(f"| {t} | {st} |" for t, st in WATCH_ROWS)
    gloss_md = ""
    for label, cats in GLOSS_GROUPS:
        items = [t for t in TERMS if t[0] in cats]
        gloss_md += f"**{label}**\n\n" + "\n".join(
            f"- **{term}**：{d}（出处：{s}）" for _g, _k, term, _a, d, s in items
        ) + "\n\n"
    return f"""# 每日要闻 · {ISSUE['date_short']}（周四）

> {ISSUE['no']}　|　覆盖：政治 / 经济 / AI·开发 / 人文社科 / 科技 / 热搜
> 来源 {len(USED_SRC)} 个 · 术语 {len(TERMS)} 条 · 热搜 {len(WATCH_ROWS)} 条。

---

## 01 政治

{_md_card(POL_CARD)}{_md_brief(POL_BRIEF)}
---

## 02 经济

{_md_card(ECO_CARD)}{pbc_block}{_md_brief(BRICS)}
---

## 03 AI·开发

{_md_card(AI_CARD)}{_md_card(DEV_CARD)}**补充观察 · GitHub Trending（2026-12-24 09:48 抓取，按今日新增排序）**

{trend_md}

**补充观察**

{_md_mini(OBS_AI)}{_md_mini([OBS_HN])}---

## 04 人文社科

{_md_card(HUM_CARD)}{''.join(_md_brief(b) for b in HUM_BRIEFS)}**补充观察 · 学习强国「理论与实践」12-23 篇目**

{_md_mini(HUM_MINI)}---

## 05 科技

{_md_card(SCI_CARD)}{''.join(_md_brief(b) for b in SCI_BRIEFS)}**补充观察**

{_md_mini(SCI_MINI)}---

## 06 热搜（TOP {len(WATCH_ROWS)}）

百度热搜榜 TOP {len(WATCH_ROWS)} · 2026-12-24 {HS_TIME} 抓取

| 热搜名称 | 热搜简要总结 |
|---|---|
{watch_rows}

---

## 名词与要点释义

{gloss_md}---

{ISSUE['name']} · {ISSUE['no']} · 生成于 {GEN}
"""


if __name__ == "__main__":
    for c in [POL_CARD, ECO_CARD, AI_CARD, DEV_CARD, HUM_CARD, SCI_CARD]:
        assert len(c["summary"]) <= 240, (c["id"], len(c["summary"]))
    html_out = build_html()
    missing = [t[1] for t in TERMS if f'data-g="{t[1]}"' not in html_out.split('<aside class="glossary-col"')[0]]
    if missing:
        raise SystemExit("以下术语未在正文中找到首次出现位置：" + ", ".join(missing))
    with open(HTML_PATH, "w", encoding="utf-8") as f:
        f.write(html_out)
    with open(MD_PATH, "w", encoding="utf-8") as f:
        f.write(build_md())
    print("HTML:", HTML_PATH, os.path.getsize(HTML_PATH), "bytes")
    print("MD  :", MD_PATH, os.path.getsize(MD_PATH), "bytes")
    print("GEN :", GEN, "| terms:", len(TERMS), "| sources:", len(USED_SRC))
