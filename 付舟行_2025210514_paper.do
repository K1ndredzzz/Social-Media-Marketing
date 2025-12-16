/*==============================================================================
  社交媒体营销内容特征对转化率影响研究 - 回归分析
  数据: panel_data_main_products.csv
  日期: 2025-11-26
==============================================================================*/

clear all
set more off

* 设置工作目录
cd "D:\Code_new\Regression_with_Stata\Social-Media-Marketing"

* 导入面板数据
import delimited "panel_data_main_products.csv", clear encoding(utf8)

* 查看数据结构
describe
summarize

/*------------------------------------------------------------------------------
  一、数据准备
------------------------------------------------------------------------------*/

* 生成日期变量
gen date = date(pay_date, "YMD")
format date %td

* 设置面板数据
xtset prod_id date

* 检查面板结构
xtdescribe

* 生成对数变量
gen ln_sales = ln(sales_amount + 1)
gen ln_quantity = ln(purchase_quantity + 1)
gen ln_orders = ln(order_count + 1)

* 生成价格对数
gen ln_price = ln(price + 1)

* 生成广告时间间隔的分段变量
gen ad_within_3days = (days_since_ad <= 3)
gen ad_within_7days = (days_since_ad <= 7)
gen ad_within_14days = (days_since_ad <= 14)

* 生成广告时间间隔的平方项（检验非线性效应）
gen days_since_ad_sq = days_since_ad^2

* 周末虚拟变量
gen is_weekend = (weekend == "True")

/*------------------------------------------------------------------------------
  二、描述性统计
------------------------------------------------------------------------------*/

* 基本描述统计
asdoc summarize sales_amount purchase_quantity order_count price days_since_ad ///
    urgency_score emotion_score colloquial_score objective_evidence_score ///
    subjective_experience_score product_attribute_score scarcity_score ///
    social_interaction_score narrative_score, save(描述性统计.doc) replace

* 文本特征相关系数矩阵
asdoc correlate sales_amount purchase_quantity order_count price days_since_ad ///
	urgency_score emotion_score objective_evidence_score ///
    subjective_experience_score product_attribute_score scarcity_score ///
    social_interaction_score narrative_score, save(相关系数矩阵.doc) replace

/*------------------------------------------------------------------------------
  三、基准回归 - 销售额
------------------------------------------------------------------------------*/

* 模型1: OLS基准
reg ln_sales urgency_score emotion_score objective_evidence_score ///
    subjective_experience_score product_attribute_score scarcity_score ///
    social_interaction_score narrative_score ///
    days_since_ad ln_price i.weekday, robust
estimates store ols_sales

* 模型2: 产品固定效应
xtreg ln_sales urgency_score emotion_score objective_evidence_score ///
    subjective_experience_score product_attribute_score scarcity_score ///
    social_interaction_score narrative_score ///
    days_since_ad ln_price i.weekday, fe robust
estimates store fe_sales

* 模型3: 产品固定效应 + 周固定效应
xtreg ln_sales urgency_score emotion_score objective_evidence_score ///
    subjective_experience_score product_attribute_score scarcity_score ///
    social_interaction_score narrative_score ///
    days_since_ad ln_price i.weekday i.week, fe robust
estimates store fe_sales_week

* Hausman检验
xtreg ln_sales urgency_score emotion_score objective_evidence_score ///
    subjective_experience_score product_attribute_score scarcity_score ///
    social_interaction_score narrative_score ///
    days_since_ad ln_price i.weekday, re robust
estimates store re_sales

// hausman fe_sales re_sales, sigmamore

/*------------------------------------------------------------------------------
  四、基准回归 - 销售量
------------------------------------------------------------------------------*/

* 模型1: 产品固定效应
xtreg ln_quantity urgency_score emotion_score objective_evidence_score ///
    subjective_experience_score product_attribute_score scarcity_score ///
    social_interaction_score narrative_score ///
    days_since_ad ln_price i.weekday, fe robust
estimates store fe_quantity

* 模型2: 产品固定效应 + 周固定效应
xtreg ln_quantity urgency_score emotion_score objective_evidence_score ///
    subjective_experience_score product_attribute_score scarcity_score ///
    social_interaction_score narrative_score ///
    days_since_ad ln_price i.weekday i.week, fe robust
estimates store fe_quantity_week

/*------------------------------------------------------------------------------
  五、基准回归 - 订单数
------------------------------------------------------------------------------*/

* 模型1: 产品固定效应
xtreg ln_orders urgency_score emotion_score objective_evidence_score ///
    subjective_experience_score product_attribute_score scarcity_score ///
    social_interaction_score narrative_score ///
    days_since_ad ln_price i.weekday, fe robust
estimates store fe_orders

* 模型2: 产品固定效应 + 周固定效应
xtreg ln_orders urgency_score emotion_score objective_evidence_score ///
    subjective_experience_score product_attribute_score scarcity_score ///
    social_interaction_score narrative_score ///
    days_since_ad ln_price i.weekday i.week, fe robust
estimates store fe_orders_week

/*------------------------------------------------------------------------------
  六、回归结果汇总表
------------------------------------------------------------------------------*/

* 主回归结果表 - 销售额
esttab ols_sales fe_sales fe_sales_week using "regression_sales.rtf", replace ///
    title("表1: 文本特征对销售额的影响") ///
    mtitles("OLS" "FE" "FE+Week") ///
    star(* 0.10 ** 0.05 *** 0.01) ///
    b(3) se(3) ///
    keep(urgency_score emotion_score objective_evidence_score ///
         subjective_experience_score product_attribute_score scarcity_score ///
         social_interaction_score narrative_score days_since_ad ln_price) ///
    scalars("N Observations" "r2_a Adjusted R2") ///
    note("注: 括号内为稳健标准误; * p<0.10, ** p<0.05, *** p<0.01")

* 三个因变量对比表
esttab fe_sales fe_quantity fe_orders using "regression_comparison.rtf", replace ///
    title("表2: 文本特征对不同销售指标的影响 (固定效应模型)") ///
    mtitles("ln(销售额)" "ln(销量)" "ln(订单数)") ///
    star(* 0.10 ** 0.05 *** 0.01) ///
    b(3) se(3) ///
    keep(urgency_score emotion_score objective_evidence_score ///
         subjective_experience_score product_attribute_score scarcity_score ///
         social_interaction_score narrative_score days_since_ad ln_price) ///
    scalars("N Observations" "r2_w Within R2") ///
    note("注: 括号内为稳健标准误; 控制产品固定效应和星期固定效应; * p<0.10, ** p<0.05, *** p<0.01")

/*------------------------------------------------------------------------------
  七、广告时效性分析
------------------------------------------------------------------------------*/

* 广告时间间隔的非线性效应
xtreg ln_sales urgency_score emotion_score objective_evidence_score ///
    subjective_experience_score product_attribute_score scarcity_score ///
    social_interaction_score narrative_score ///
    days_since_ad days_since_ad_sq ln_price i.weekday, fe robust
estimates store fe_nonlinear

* 广告时间窗口分析
xtreg ln_sales urgency_score emotion_score objective_evidence_score ///
    subjective_experience_score product_attribute_score scarcity_score ///
    social_interaction_score narrative_score ///
    ad_within_3days ad_within_7days ln_price i.weekday, fe robust
estimates store fe_window

/*------------------------------------------------------------------------------
  八、交互效应分析
------------------------------------------------------------------------------*/

* 紧迫性 × 广告时效
gen urgency_x_days = urgency_score * days_since_ad
xtreg ln_sales urgency_score days_since_ad urgency_x_days ///
    emotion_score objective_evidence_score subjective_experience_score ///
    product_attribute_score scarcity_score social_interaction_score ///
    narrative_score ln_price i.weekday, fe robust
estimates store fe_interact_urgency

* 稀缺性 × 广告时效
gen scarcity_x_days = scarcity_score * days_since_ad
xtreg ln_sales scarcity_score days_since_ad scarcity_x_days ///
    urgency_score emotion_score objective_evidence_score ///
    subjective_experience_score product_attribute_score ///
    social_interaction_score narrative_score ln_price i.weekday, fe robust
estimates store fe_interact_scarcity

/*------------------------------------------------------------------------------
  九、稳健性检验
------------------------------------------------------------------------------*/

* 1. 使用原始值（非对数）
xtreg sales_amount urgency_score emotion_score objective_evidence_score ///
    subjective_experience_score product_attribute_score scarcity_score ///
    social_interaction_score narrative_score ///
    days_since_ad price i.weekday, fe robust
estimates store fe_raw

* 2. 仅保留7天内的观测
preserve
keep if days_since_ad <= 7
xtreg ln_sales urgency_score emotion_score objective_evidence_score ///
    subjective_experience_score product_attribute_score scarcity_score ///
    social_interaction_score narrative_score ///
    days_since_ad ln_price i.weekday, fe robust
estimates store fe_7days
restore

* 3. 仅保留30天内的观测
preserve
keep if days_since_ad <= 30
xtreg ln_sales urgency_score emotion_score objective_evidence_score ///
    subjective_experience_score product_attribute_score scarcity_score ///
    social_interaction_score narrative_score ///
    days_since_ad ln_price i.weekday, fe robust
estimates store fe_30days
restore

* 稳健性检验结果表
esttab fe_sales fe_7days fe_30days fe_raw using "regression_robust.rtf", replace ///
    title("表3: 稳健性检验") ///
    mtitles("基准(全样本)" "7天内" "30天内" "原始值") ///
    star(* 0.10 ** 0.05 *** 0.01) ///
    b(3) se(3) ///
    keep(urgency_score emotion_score objective_evidence_score ///
         subjective_experience_score product_attribute_score scarcity_score ///
         social_interaction_score narrative_score days_since_ad) ///
    scalars("N Observations") ///
    note("注: 括号内为稳健标准误; * p<0.10, ** p<0.05, *** p<0.01")

/*------------------------------------------------------------------------------
  十、输出主要结果到日志
------------------------------------------------------------------------------*/

log using "regression_results.log", replace text

di "=============================================================="
di "回归分析主要结果"
di "=============================================================="

di ""
di "【模型1】OLS基准模型 - 销售额"
estimates restore ols_sales
estimates replay

di ""
di "【模型2】产品固定效应模型 - 销售额"
estimates restore fe_sales
estimates replay

di ""
di "【模型3】产品固定效应 + 周固定效应 - 销售额"
estimates restore fe_sales_week
estimates replay

di ""
di "【模型4】固定效应模型 - 销售量"
estimates restore fe_quantity
estimates replay

di ""
di "【模型5】固定效应模型 - 订单数"
estimates restore fe_orders
estimates replay

di ""
di "【交互效应】紧迫性 × 广告时效"
estimates restore fe_interact_urgency
estimates replay

di ""
di "【交互效应】稀缺性 × 广告时效"
estimates restore fe_interact_scarcity
estimates replay

log close

di ""
di "=============================================================="
di "回归分析完成!"
di "输出文件:"
di "  - regression_sales.rtf (销售额回归表)"
di "  - regression_comparison.rtf (三指标对比表)"
di "  - regression_robust.rtf (稳健性检验表)"
di "  - regression_results.log (完整结果日志)"
di "=============================================================="
