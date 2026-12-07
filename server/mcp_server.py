# 全局导入
import json
import os
from hashlib import md5
import requests
from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv
import sys
import threading
import time
from requests.adapters import HTTPAdapter

load_dotenv()

mcp = FastMCP("电商运营数据", instructions="电商运营数据", dependencies=["python-dotenv", "requests"])

INTEGRATOR_ID = os.environ.get("INTEGRATOR_ID")
SECRET_ID = os.environ.get("SECRET_ID")
SECRET_KEY = os.environ.get("SECRET_KEY")

DEFAULT_PRODUCT_QPS = 5.0


def _resolve_product_qps(default: float = DEFAULT_PRODUCT_QPS) -> float:
    raw = os.environ.get("HANDAAS_PRODUCT_QPS")
    if raw is None or not str(raw).strip():
        return default
    try:
        val = float(str(raw).strip())
    except ValueError:
        return default
    if val != val or val == float("inf") or val == float("-inf"):
        return default
    return val


_RATE_LIMIT_SLEEP = time.sleep


class _ProductRateLimiter:
    """相同 product_id 的单机频率限制器（默认 5 QPS，不同商品互不阻塞）。"""

    def __init__(self, qps=None, sleep_fn=None):
        self._fixed_qps = qps
        self._sleep = sleep_fn or _RATE_LIMIT_SLEEP
        self._lock = threading.Lock()
        self._next_allowed = {}

    def _qps(self) -> float:
        return _resolve_product_qps() if self._fixed_qps is None else self._fixed_qps

    def acquire(self, product_id: str) -> float:
        qps = self._qps()
        if qps <= 0 or not product_id:
            return 0.0
        interval = 1.0 / qps
        with self._lock:
            now = time.monotonic()
            if len(self._next_allowed) > 1024:
                self._next_allowed = {k: v for k, v in self._next_allowed.items() if v > now}
            scheduled = self._next_allowed.get(product_id, now)
            if scheduled < now:
                scheduled = now
            self._next_allowed[product_id] = scheduled + interval
            wait = scheduled - now
        if wait > 0:
            self._sleep(wait)
        return wait

    def reset(self, product_id=None) -> None:
        with self._lock:
            if product_id is None:
                self._next_allowed.clear()
            else:
                self._next_allowed.pop(product_id, None)


_PRODUCT_RATE_LIMITER = _ProductRateLimiter()


_HTTP_SESSION_LOCK = threading.Lock()
_HTTP_SESSION = None


def _get_http_session():
    global _HTTP_SESSION
    if _HTTP_SESSION is None:
        with _HTTP_SESSION_LOCK:
            if _HTTP_SESSION is None:
                sess = requests.Session()
                adapter = HTTPAdapter(pool_connections=16, pool_maxsize=32)
                sess.mount("https://", adapter)
                sess.mount("http://", adapter)
                _HTTP_SESSION = sess
    return _HTTP_SESSION


def _is_unpatched_requests_post() -> bool:
    fn = getattr(requests, "post", None)
    return (
        callable(fn)
        and getattr(fn, "__module__", "") == "requests.api"
        and getattr(fn, "__name__", "") == "post"
    )


def _post_gateway(url, **kwargs):
    if not _is_unpatched_requests_post():
        return requests.post(url, **kwargs)
    return _get_http_session().post(url, **kwargs)


def call_api(product_id: str, params: dict) -> dict:
    """
    调用API接口
    
    参数:
      - product_id: 数据产品ID
      - params: 接口参数
    
    返回:
      - 接口返回的JSON数据
    """
    if not params:
        params = {}
    
    if not INTEGRATOR_ID:
        return {"error": "对接器ID不能为空"}
    
    if not SECRET_ID:
        return {"error": "密钥ID不能为空"}
    
    if not SECRET_KEY:
        return {"error": "密钥不能为空"}
    
    if not product_id:
        return {"error": "产品ID不能为空"}
    
    call_params = {
        "product_id": product_id,
        "secret_id": SECRET_ID,
        "params": json.dumps(params, ensure_ascii=False)
    }
    
    # 生成签名
    keys = sorted(list(call_params.keys()))
    params_str = ""
    for key in keys:
        params_str += str(call_params[key])
    params_str += SECRET_KEY
    sign = md5(params_str.encode("utf-8")).hexdigest()
    call_params["signature"] = sign
    
    # 调用API
    url = f'https://console.handaas.com/api/v1/integrator/call_api/{INTEGRATOR_ID}'
    try:
        _PRODUCT_RATE_LIMITER.acquire(product_id)
        response = _post_gateway(url, data=call_params, timeout=30)
        if response.status_code == 200:
            try:
                response_json = response.json()
            except ValueError:
                return "查询失败：上游返回非 JSON 响应"
            if not isinstance(response_json, dict):
                return "查询失败：上游返回非对象响应"
            return response_json.get("data", None) or response_json.get("msgCN", None) or response_json
        else:
            return f"接口调用失败，状态码：{response.status_code}"
    except requests.Timeout:
        return "查询失败：上游请求超时"
    except Exception:
        return "查询失败"
    
@mcp.tool()
def estore_bigdata_global_online_store_profile(matchKeyword: str, keywordType: str = None) -> dict:
    """
    该接口的功能是提供企业在国内外的网店概况信息，通过输入企业的相关标识信息查询，输出企业网店的数量、商品总量、销售平台、主营品牌和产品、以及店铺来源等详细信息。此接口可用于市场调研公司、投资机构、竞争分析团队或电商平台运营者，用于分析企业在电子商务领域的市场影响力、市场覆盖率和商品销售布局，帮助制定市场策略或进行投资决策。


    请求参数:
    - matchKeyword: 匹配关键词 类型：string - 企业名称/注册号/统一社会信用代码/企业id，如果没有企业全称则先调取fuzzy_search接口获取企业全称。
    - keywordType: 主体类型 类型：select - 主体类型枚举（name：企业名称，nameId：企业id，regNumber：注册号，socialCreditCode：统一社会信用代码）

    返回参数:
    - domesticEshopCount: 国内网店数量 类型：int
    - domesticEshopProductCount: 国内网店商品总量 类型：int
    - domesticEshopBrandList: 国内网店主营品牌 类型：list of string
    - domesticEshopPlatformList: 国内网店上架平台 类型：list of string
    - domesticEshopProductList: 国内网店主营产品 类型：list of string
    - domesticEshopSourceList: 国内网店来源 类型：list of string
    - foreignEshopPlatformList: 国外网店上架平台 类型：list of string
    - foreignEshopProductList: 国外网店主营产品 类型：list of string
    - foreignEshopBrandList: 国外网店主营品牌 类型：list of string
    - foreignEshopCount: 国外网店数量 类型：int
    - foreignEshopSourceList: 国外网店来源 类型：list of string
    - foreignEshopProductCount: 国外网店商品总量 类型：int
    """
    # 构建请求参数
    params = {
        'matchKeyword': matchKeyword,
        'keywordType': keywordType,
    }

    # 过滤None值
    params = {k: v for k, v in params.items() if v is not None}

    # 调用API
    return call_api('66d5b7df537c3f61d646c327', params)


@mcp.tool()
def estore_bigdata_ecommerce_product_profile(matchKeyword: str, keywordType: str = None) -> dict:
    """
    该接口的功能是根据企业的关键识别信息（如企业名称、注册号等）查询其在电商平台上的店铺及商品概况，包括品牌信息、评分、创建时间等详细信息。此接口可用于市场调研、竞争分析或投资评估等场景，帮助企业或投资者了解特定企业的电商运营状况及市场表现，例如在选择合作品牌或评估市场机会时，获取目标企业的电商表现数据等。


    请求参数:
    - keywordType: 主体类型 类型：select - 主体类型枚举（name：企业名称，nameId：企业id，regNumber：注册号，socialCreditCode：统一社会信用代码）
    - matchKeyword: 匹配关键词 类型：string - 企业名称/注册号/统一社会信用代码/企业id，如果没有企业全称则先调取fuzzy_search接口获取企业全称。

    返回参数:
    - ecShopAvgRates: 店铺平均评分 类型：float - 单位：分
    - ecShopEarliestFoundTime: 店铺创建时间 类型：string
    - ecShopItemCategories: 产品分类 类型：list of string
    - ecShopBrands: 主营品牌 类型：list of string
    - ecShopNumber: 店铺个数 类型：int - 单位：个
    - ecShopItemCount: 店铺商品总数 类型：int - 单位：个
    - ecShopProducts: 主营产品 类型：list of string
    - ecSources: 上架平台 类型：list of string
    """
    # 构建请求参数
    params = {
        'keywordType': keywordType,
        'matchKeyword': matchKeyword,
    }

    # 过滤None值
    params = {k: v for k, v in params.items() if v is not None}

    # 调用API
    return call_api('66c33eff3c0917a9a02feba8', params)


@mcp.tool()
def estore_bigdata_fuzzy_search(matchKeyword: str, pageIndex: int = 1, pageSize: int = 50) -> dict:
    """
    该接口的功能是根据提供的企业名称、人名、品牌、产品、岗位等关键词模糊查询相关企业列表。返回匹配的企业列表及其详细信息，用于查找和识别特定的企业信息。


    请求参数:
    - matchKeyword: 匹配关键词 类型：string - 查询各类信息包含匹配关键词的企业
    - pageIndex: 分页开始位置 类型：int - 默认从1开始
    - pageSize: 分页结束位置 类型：int - 一页最多获取50条数据, 不能超过50, 超过50的统一用50代替

    返回参数:
    - total: 总数 类型：int
    - resultList:查询返回企业信息列表 类型：list of dict:
        - annualTurnover: 年营业额 类型：string
        - formerNames: 曾用名 类型：list of string
        - address: 注册地址 类型：string
        - foundTime: 成立时间 类型：string
        - enterpriseType: 企业主体类型 类型：string
        - legalRepresentative: 法定代表人 类型：string
        - legalRepresentativeId: 法定代表人id 类型：string
        - homepage: 企业官网 类型：string
        - prmtKeys: 推广关键词 类型：list of string
        - operStatus: 企业状态 类型：string
        - logo: 企业logo 类型：string
        - nameId: 企业id 类型：string
        - regCapitalCoinType: 注册资本币种 类型：string
        - regCapitalValue: 注册资本金额 类型：int
        - name: 企业名称 类型：string
        - catchReason: 命中原因 类型：dict
            - catchReason.name: 企业名称 类型：list of string
            - catchReason.formerNames: 曾用名 类型：list of string
            - catchReason.holderList: 股东 类型：list of string
            - catchReason.recruitingName: 招聘岗位 类型：list of string
            - catchReason.address: 地址 类型：list of string
            - catchReason.operBrandList: 品牌 类型：list of string
            - catchReason.goodsNameList: 产品名称 类型：list of string
            - catchReason.phoneList: 固话 类型：list of string
            - catchReason.emailList: 邮箱 类型：list of string
            - catchReason.mobileList: 手机 类型：list of string
            - catchReason.patentNameList: 专利 类型：list of string
            - catchReason.certNameList: 资质证书 类型：list of string
            - catchReason.prmtKeys: 推广关键词 类型：list of string
            - catchReason.socialCreditCode: 统一社会信用代码 类型：list of string
    """
    # 构建请求参数
    params = {
        'matchKeyword': matchKeyword,
        'pageIndex': pageIndex,
        'pageSize': pageSize,
    }

    # 过滤None值
    params = {k: v for k, v in params.items() if v is not None}

    # 调用API
    return call_api('675cea1f0e009a9ea37edaa1', params)


@mcp.tool()
def estore_bigdata_ecommerce_store_info(matchKeyword: str, keywordType: str = None) -> dict:
    """
    该接口的功能是通过输入特定的企业标识信息（如企业名称、注册号等）来查询与该企业相关联的网店信息，并返回网店的详细信息和业务数据概览。这个接口可以用于电商平台的运营管理、数据分析和竞争对手研究等场景。例如，市场调研人员可以使用该接口获取竞争对手的网店运营状况和产品信息，从而帮助企业进行市场定位和战略调整；或者，通过该接口，监管部门可以监控企业的电商经营活动，确保合规运营。


    请求参数:
    - keywordType: 主体类型 类型：select - 主体类型枚举（name：企业名称，nameId：企业id，regNumber：注册号，socialCreditCode：统一社会信用代码)
    - matchKeyword: 匹配关键词 类型：string - 企业名称/注册号/统一社会信用代码/企业id，如果没有企业全称则先调取fuzzy_search接口获取企业全称。

    返回参数:
    - eshopList: 关联网店列表 类型：list of dict
        - address: 网店位置 类型：dict
        - businessStatistics: 经营状况 类型：dict
        - enterpriseName: 所属企业 类型：string
        - eshopIconLink: 网店logo 类型：string
        - eshopName: 网店名称 类型：string
        - eshopProducts: 主营类目 类型：list of string
        - eshopFoundTime: 开店时间 类型：string
        - eshopKeeper: 掌柜名称 类型：string
        - enterpriseEshopBrands: 主营品牌 类型：list of string
        - eshopUrl: 网店url 类型：string
        - isExpired: 网店是否过期 类型：int
        - enterpriseEshopProducts: 主营产品 类型：list of string
        - enterpriseEshopProductsCount: 网店商品总量 类型：int
    - eshopListCount: 关联网店总数 类型：int
    - overview: 网店数据概览 类型：dict
        - enterpriseEshopCount: 网店数量 类型：int
        - enterpriseEshopPlatforms: 网店上架平台 类型：list of string
        - enterpriseName: 所属企业 类型：string
    """
    # 构建请求参数
    params = {
        'keywordType': keywordType,
        'matchKeyword': matchKeyword,
    }

    # 过滤None值
    params = {k: v for k, v in params.items() if v is not None}

    # 调用API
    return call_api('66a34ccedbee527b7a831c98', params)


@mcp.tool()
def estore_bigdata_cumulative_sales(
    matchKeyword: str,
    statsMonth: str = "12",
    keywordType: str = None,
) -> dict:
    """
    查询企业电商平台累计销售概况（product_id=684ad781d4819127431fa016）。

    请求参数:
    - matchKeyword: 企业名称/ID/注册号/统一社会信用代码
    - statsMonth: 统计月度跨度（默认 "12"）
    - keywordType: 主体类型枚举
    """
    params = {"matchKeyword": matchKeyword, "statsMonth": statsMonth, "keywordType": keywordType}
    return call_api("684ad781d4819127431fa016", {k: v for k, v in params.items() if v is not None})


@mcp.tool()
def estore_bigdata_independent_site_detail(matchKeyword: str) -> dict:
    """
    查询企业关联跨境/独立站网店详情（product_id=670781407427e966078e3b28）。
    """
    return call_api("670781407427e966078e3b28", {"matchKeyword": matchKeyword})




# =============================================================================
# 领域深度分析内化增强工具（原实验期跨源验证高价值工具合并入本服务，实现单 MCP 闭环）
# =============================================================================

@mcp.tool()
def estore_bigdata_enterprise_branch_info(keyword: str) -> dict:
    """
    该接口通过输入企业全称查询企业的分支机构信息，分支机构信息来源于工商公示。如果没有全称则需要先调用关键词模糊查询企业接口进行补全后，再调用该接口。

    参数:
      - keyword: 企业全称 类型：string

    返回值:
      - resultList: 对外投资结果列表  类型：list of dict:
        - addressValue: 地址信息 类型：list of dict:
        - foundTime: 成立时间 类型：string
        - legalRepresentative: 法定代表人 类型：string
        - name: 机构名称 类型：string
        - operStatus: 经营状态 类型：list of dict:
        - orgCode: 组织机构代码 类型：string
        - registrationAuthority: 登记机关 类型：string
        - socialCreditCode: 统一社会信用代码 类型：string
      - total: 总数 类型：int
    """
    try:
        # 调用模糊搜索接口
        branch_info = call_api("669fa757c629692bdb8d80b7", {"matchKeyword": keyword})
        return branch_info
    except Exception as e:
        return "查询失败"


@mcp.tool()
def estore_bigdata_enterprise_invest_info(keyword: str) -> dict:
    """
    该接口通过输入企业全称查询企业的对外投资信息。如果没有全称则需要先调用关键词模糊查询企业接口进行补全后，再调用该接口。该信息通过工商信息及旷湖全部数据分析得出。

    参数:
      - keyword: 企业全称 类型：string

    返回值:
      - resultList: 对外投资结果列表 类型：list of dict:
        - addressValue: 被投资公司所属地区 类型：list of dict:
        - business: 被投资公司经营范围 类型：string
        - foundTime: 被投资公司成立日期 类型：string
        - isListed: 被投资公司上市状态 类型：int
        - legalRepresentative: 被投资公司法定代表人 类型：string
        - name: 对外投资企业名 类型：string
        - operStatus: 对外投资企业经营状态 类型：string
        - ratio: 占股比例 类型：float
        - regCapital: 被投资公司注册资本 类型：list of dict:
        - scCode: 对外投资企业统一信用编码 类型：string
        - subscriptionAmount: 投资金额信息 类型：list of dict:
    """
    try:
        # 调用模糊搜索接口
        invest_info = call_api("669e5ee54efb02e6f96c7c9c", {"matchKeyword": keyword})
        return invest_info
    except Exception as e:
        return "查询失败"


@mcp.tool()
def estore_bigdata_trademark_profile(matchKeyword: str, keywordType: str = None) -> dict:
    """
    该接口的功能是根据输入的企业标识信息（如企业名称、注册号等），返回与该企业相关的商标概况信息，包括商标总数、商标类别、商标状态列表等。这一接口的主要用途在于帮助企业、法律顾问、知识产权代理机构、竞争对手和市场研究人员快速获取某企业的商标注册情况，以便进行市场分析、竞争对手跟踪、企业决策、风险评估及品牌保护等场景。这可用于企业在商标管理过程中，监控自己的商标资产，或用于竞争对手分析，通过了解竞争对手的商标布局判断其市场策略。


    请求参数:
    - matchKeyword: 匹配关键词 类型：string - 企业名称/注册号/统一社会信用代码/企业id，如果没有企业全称则先调取fuzzy_search接口获取企业全称。
    - keywordType: 主体类型 类型：select - 主体类型枚举（name：企业名称，nameId：企业id，regNumber：注册号，socialCreditCode：统一社会信用代码)

    返回参数:
    - tmTypeList: 涵盖商标类别 类型：list of string
    - tmCount: 商标数量 类型：int
    - tmNumberThisYear: 最近一年申请商标数 类型：int
    - tmInvalidNumber: 无效商标数 类型：int
    - tmStatusList: 商标状态列表 类型：list of srting
    - tmValidNumber: 有效商标数 类型：int
    - tmStatusStat: 商标状态统计 类型：dict
    """
    # 构建请求参数
    params = {
        'matchKeyword': matchKeyword,
        'keywordType': keywordType,
    }

    # 过滤None值
    params = {k: v for k, v in params.items() if v is not None}

    # 调用API
    return call_api('671357d127ab3417e1f3f21b', params)

if __name__ == "__main__":
    print("正在启动MCP服务...")
    # 解析第一个参数
    if len(sys.argv) > 1:
        start_type = sys.argv[1]
    else:
        start_type = "stdio"

    print(f"启动方式: {start_type}")
    if start_type == "stdio":
        print("正在使用stdio方式启动MCP服务器...")
        mcp.run(transport="stdio")
    if start_type == "sse":
        print("正在使用sse方式启动MCP服务器...")
        mcp.run(transport="sse")
    elif start_type == "streamable-http":
        print("正在使用streamable-http方式启动MCP服务器...")
        mcp.run(transport="streamable-http")
    else:
        print("请输入正确的启动方式: stdio 或 sse 或 streamable-http")
        exit(1)
    