# 电商运营数据

[该MCP服务提供全面的电商平台企业信息查询功能，包括电商店铺信息、销售数据分析、产品类别统计等，帮助用户了解企业的电商业务布局。](https://www.handaas.com/)


## 主要功能

- 🔍 企业关键词模糊搜索
- 🛒 全球网店概况查询
- 📊 电商产品概况分析
- 🏬 电商店铺信息查询
- 📦 产品类别统计
- 🌐 平台分布分析
- 📈 电商平台累计销售概况
- 🌍 跨境独立站网店详情查询
- 🏬 企业分支机构网络查询
- 🌐 企业对外投资与子公司穿透查询
- ™️ 企业商标概况与类别分布查询

## 环境要求

- Python 3.10+
- 依赖包：python-dotenv, requests, mcp

## 本地快速启动

### 1. 克隆项目
```bash
git clone https://github.com/handaas/estore-mcp-server
cd estore-mcp-server
```

### 2. 创建虚拟环境&安装依赖

```bash
python -m venv mcp_env && source mcp_env/bin/activate
pip install -r requirements.txt
```

### 3. 环境配置

复制环境变量模板并配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件，配置以下环境变量：

```env
INTEGRATOR_ID=your_integrator_id
SECRET_ID=your_secret_id
SECRET_KEY=your_secret_key
```

### 4. streamable-http启动服务

```bash
python server/mcp_server.py streamable-http
```

服务将在 `http://localhost:8000` 启动。

#### 支持启动方式 stdio 或 sse 或 streamable-http

### 5. Cursor / Cherry Studio MCP配置

```json
{
  "mcpServers": {
    "handaas-mcp-server": {
      "type": "streamableHttp",
      "url": "http://127.0.0.1:8000/mcp"
    }
  }
}
```

## STDIO版安装部署

### 设置Cursor / Cherry Studio MCP配置

```json
{
  "mcpServers": {
    "estore-mcp-server": {
      "command": "uv",
      "args": ["run", "mcp", "run", "{workdir}/server/mcp_server.py"],
      "env": {
        "PATH": "{workdir}/mcp_env/bin:$PATH",
        "PYTHONPATH": "{workdir}/mcp_env",
        "INTEGRATOR_ID": "your_integrator_id",
        "SECRET_ID": "your_secret_id",
        "SECRET_KEY": "your_secret_key"
      }
    }
  }
}
```

## 使用官方Remote服务

### 1. 直接设置Cursor / Cherry Studio MCP配置

```json
{
  "mcpServers": {
    "estore-mcp-server":{
      "type": "streamableHttp",
      "url": "https://mcp.handaas.com/estore/estore_bigdata?token={token}"  
      }
  }
}
```

### 注意：integrator_id、secret_id、secret_key及token需要登录 https://www.handaas.com/ 进行注册开通平台获取


## 可用工具

本服务共提供 **9 个工具**：

| 序号 | 工具英文名 | 工具中文名 | 核心说明 |
| ---: | --- | --- | --- |
| 1 | `estore_bigdata_fuzzy_search` | 关键词查询企业 | 按企业名称、人名、品牌、产品、岗位等关键词模糊查询相关企业列表 |
| 2 | `estore_bigdata_global_online_store_profile` | 企业国内外网店概况 | 提供企业在国内外的网店概况信息，通过输入企业的相关标识信息查询，输出企业网店的数量、商品总量、… |
| 3 | `estore_bigdata_ecommerce_product_profile` | 企业电商商品概况 | 企业的关键识别信息（如企业名称、注册号等）查询其在电商平台上的店铺及商品概况，包括品牌信息、评… |
| 4 | `estore_bigdata_ecommerce_store_info` | 电商网店信息 | 输入特定的企业标识信息（如企业名称、注册号等）来查询与该企业相关联的网店信息，并返回网店的详细… |
| 5 | `estore_bigdata_cumulative_sales` | 企业累计销售情况 | 查询企业电商平台累计销售概况 |
| 6 | `estore_bigdata_independent_site_detail` | 独立站详情 | 查询企业关联跨境/独立站网店详情 |
| 7 | `estore_bigdata_enterprise_branch_info` | 分支机构 | 查询企业全国分公司与营业部等工商分支机构清单及经营状态 |
| 8 | `estore_bigdata_enterprise_invest_info` | 对外投资 | 查询企业控股及参股子公司清单、持股比例、认缴金额与经营状态 |
| 9 | `estore_bigdata_trademark_profile` | 商标概况 | 统计企业名下商标总量、有效状态分布及国际分类结构 |

### 1. estore_bigdata_fuzzy_search
**功能**: 企业关键词模糊查询

根据提供的企业名称、人名、品牌、产品、岗位等关键词模糊查询相关企业列表。

**参数**:
- `matchKeyword` (必需): 匹配关键词 - 查询各类信息包含匹配关键词的企业
- `pageIndex` (可选): 分页开始位置
- `pageSize` (可选): 分页结束位置 - 一页最多获取50条数据

**返回值**:
- `total`: 总数
  - `nameId`: 企业id
  - `name`: 企业名称
  - `socialCreditCode`: 统一社会信用代码
  - `legalRepresentative`: 法定代表人
  - `enterpriseType`: 企业主体类型
  - `operStatus`: 企业状态
  - `address`: 注册地址
  - `foundTime`: 成立时间
  - `regCapitalValue`: 注册资本金额
  - `catchReason`: 命中原因

### 2. estore_bigdata_global_online_store_profile
**功能**: 全球网店概况查询

提供企业在国内外的网店概况信息，包括网店数量、商品总量、销售平台、主营品牌和产品等详细信息。

**参数**:
- `matchKeyword` (必需): 匹配关键词 - 企业名称/注册号/统一社会信用代码/企业id
- `keywordType` (可选): 主体类型枚举 - name/nameId/regNumber/socialCreditCode

**返回值**:
- `domesticEshopCount`: 国内网店数量
- `domesticEshopProductCount`: 国内网店商品总量
- `domesticEshopBrandList`: 国内网店主营品牌
- `domesticEshopPlatformList`: 国内网店上架平台
- `domesticEshopProductList`: 国内网店主营产品
- `domesticEshopSourceList`: 国内网店来源
- `foreignEshopCount`: 国外网店数量
- `foreignEshopProductCount`: 国外网店商品总量
- `foreignEshopBrandList`: 国外网店主营品牌
- `foreignEshopPlatformList`: 国外网店上架平台
- `foreignEshopProductList`: 国外网店主营产品
- `foreignEshopSourceList`: 国外网店来源

### 3. estore_bigdata_ecommerce_product_profile
**功能**: 电商产品概况分析

查询企业在电商平台上的店铺及商品概况，包括品牌信息、评分、创建时间等详细信息。

**参数**:
- `matchKeyword` (必需): 匹配关键词 - 企业名称/注册号/统一社会信用代码/企业id
- `keywordType` (可选): 主体类型枚举 - name/nameId/regNumber/socialCreditCode

**返回值**:
- `ecShopNumber`: 店铺个数
- `ecShopItemCount`: 店铺商品总数
- `ecShopAvgRates`: 店铺平均评分（分）
- `ecShopEarliestFoundTime`: 店铺创建时间
- `ecShopItemCategories`: 产品分类
- `ecShopBrands`: 主营品牌
- `ecShopProducts`: 主营产品
- `ecSources`: 上架平台

### 4. estore_bigdata_ecommerce_store_info
**功能**: 电商店铺信息查询

查询与企业相关联的网店信息，返回网店的详细信息和业务数据概览。

**参数**:
- `matchKeyword` (必需): 匹配关键词 - 企业名称/注册号/统一社会信用代码/企业id
- `keywordType` (可选): 主体类型枚举 - name/nameId/regNumber/socialCreditCode

**返回值**:
- `eshopListCount`: 关联网店总数
- `enterpriseEshopCount`: 网店数量
- `enterpriseEshopProductsCount`: 网店商品总量
- `enterpriseEshopBrands`: 主营品牌
- `enterpriseEshopProducts`: 主营产品
- `enterpriseEshopPlatforms`: 网店上架平台
- `eshopList`: 关联网店列表
  - `eshopName`: 网店名称
  - `eshopKeeper`: 掌柜名称
  - `eshopFoundTime`: 开店时间
  - `eshopUrl`: 网店url
  - `eshopIconLink`: 网店logo
  - `eshopProducts`: 主营类目
  - `enterpriseName`: 所属企业
  - `address`: 网店位置
  - `businessStatistics`: 经营状况
  - `isExpired`: 网店是否过期
- `overview`: 网店数据概览

### 5. estore_bigdata_cumulative_sales
**功能**: 电商平台累计销售概况

查询企业在电商平台的累计销售统计概况。

**参数**:
- `matchKeyword` (必需): 匹配关键词 - 企业名称/注册号/统一社会信用代码/企业id
- `statsMonth` (可选): 统计月度跨度，默认 `"12"`
- `keywordType` (可选): 主体类型 - name：企业名称，nameId：企业id，regNumber：注册号，socialCreditCode：统一社会信用代码

**返回值**:
- 电商平台累计销量及销售额统计概况

### 6. estore_bigdata_independent_site_detail
**功能**: 跨境/独立站网店详情查询

查询企业关联的跨境或独立站网店详情信息。

**参数**:
- `matchKeyword` (必需): 匹配关键词 - 独立站域名或网店标识

**返回值**:
- 独立站网店基础信息与运营概况

### 7. estore_bigdata_enterprise_branch_info
**功能**: 分支机构

查询企业工商公示的分支机构信息，返回分公司名称、负责人、成立日期、所在地区与经营状态，用于核验区域网点与母体直营门店布局。

**参数**:
- `keyword` (必需): 企业全称

**返回值**:
- `total`: 分支机构总数
- `resultList`: 分支机构列表（含机构名称、负责人、成立日期与经营状态等）

### 8. estore_bigdata_enterprise_invest_info
**功能**: 对外投资

查询企业对外投资信息，返回被投资企业名称、统一社会信用代码、持股比例、认缴出资额、法定代表人与经营状态，用于集团子公司归集与关联排查。

**参数**:
- `keyword` (必需): 企业全称

**返回值**:
- `total`: 对外投资企业总数
- `resultList`: 对外投资列表（含被投资企业名称、持股比例、认缴金额、成立日期与经营状态等）

### 9. estore_bigdata_trademark_profile
**功能**: 商标概况

查询企业商标概况统计，返回商标总量、有效/在申/无效状态分布及 45 类国际分类分布，用于核验线上商品或店铺的品牌自主权属底座。

**参数**:
- `matchKeyword` (必需): 匹配关键词 - 企业名称/注册号/统一社会信用代码/企业id，如果没有企业全称则先调取fuzzy_search接口获取企业全称。
- `keywordType` (可选): 主体类型 - 主体类型枚举（name：企业名称，nameId：企业id，regNumber：注册号，socialCreditCode：统一社会信用代码)

**返回值**:
- 商标总量、法律状态分布（已注册/申请中/无效等）统计
- 国际分类分布与历年商标申请趋势统计

## 使用场景

1. **电商运营分析**: 了解企业在各电商平台的运营情况和市场表现
2. **竞争对手研究**: 分析竞争对手的电商布局和销售策略
3. **市场调研**: 研究特定行业的电商发展趋势和市场机会
4. **投资决策**: 评估企业的电商业务发展潜力和商业价值
5. **合作伙伴选择**: 寻找优质的电商合作伙伴和供应商
6. **品牌监控**: 监控企业品牌在电商平台的表现和声誉
7. **供应链分析**: 了解企业的电商供应链和产品分布

## 使用注意事项

1. **企业全称要求**: 在调用需要企业全称的接口时，如果没有企业全称则先调取estore_bigdata_fuzzy_search接口获取企业全称
2. **平台差异**: 不同电商平台的数据结构和统计方式可能有所差异
3. **数据时效性**: 电商数据更新频率较高，建议关注数据时间戳
4. **销售数据**: 部分销售数据可能为估算值，仅供参考
5. **国际数据**: 国外网店数据的完整性和准确性可能受限于数据来源
6. **店铺状态**: 注意区分活跃店铺和已关闭店铺的状态

## 使用提问示例


### estore_bigdata_global_online_store_profile (全球网店概况查询)
3. 小米在国内外有多少个网店？主要销售哪些品牌和产品？
4. 华为的全球网店分布情况如何？商品总量有多少？
5. 比亚迪的电商业务覆盖哪些平台？国外网店情况怎样？

### estore_bigdata_ecommerce_product_profile (电商产品概况分析)
6. 小米的电商店铺有多少个？平均评分如何？
7. 华为的网店商品总数是多少？主要产品类别有哪些？
8. 比亚迪的电商店铺创建时间最早是什么时候？主营品牌是什么？

### estore_bigdata_ecommerce_store_info (电商店铺信息查询)
9. 小米关联的网店总数有多少？店铺详细信息如何？
10. 华为的网店主要分布在哪些平台？掌柜名称都是什么？
11. 比亚迪的电商店铺经营状况如何？有过期的店铺吗？

### estore_bigdata_cumulative_sales (电商平台累计销售概况)
1. 查询某品牌企业近 12 个月的电商平台累计销售概况

### estore_bigdata_independent_site_detail (跨境/独立站网店详情查询)
1. 查询某跨境独立站网店的详细信息
