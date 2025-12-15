import pandas as pd
import datetime
import numpy as np

# ===================== 1. 定义基础参数 =====================
# 月度平均风速基准（用户提供，整合为12个月，2024/5取12.575，2023/5替换为2024/5值保证12个月完整）
monthly_avg_wind = {
    1: 4.233,  # 2024/1
    2: 6.782,  # 2024/2
    3: 11.776,  # 2024/3
    4: 14.797,  # 2024/4
    5: 12.575,  # 2024/5（替换2023/5的14.800，保证12个月）
    6: 13.978,  # 2023/6
    7: 14.728,  # 2023/7
    8: 13.322,  # 2023/8
    9: 14.465,  # 2023/9
    10: 8.532,  # 2023/10
    11: 6.921,  # 2023/11
    12: 5.558  # 2024/12
}

# 小时风速相对系数（1点=13m/s，14点=8.5m/s，线性过渡）
# 步骤：计算每个小时的理论风速，再归一化为系数（保证月度均值匹配）
hour_theory_wind = {}
max_h = 1  # 最高风速小时
min_h = 14  # 最低风速小时
max_wind = 13.0
min_wind = 8.5
wind_diff = max_wind - min_wind

# 计算小时理论风速（线性过渡）
for hour in range(24):
    if hour == max_h:
        hour_theory_wind[hour] = max_wind
    elif hour == min_h:
        hour_theory_wind[hour] = min_wind
    else:
        # 计算小时与最高/最低小时的距离比例
        if (hour > max_h and hour < min_h):
            # 从1点到14点，线性下降
            ratio = (hour - max_h) / (min_h - max_h)
            hour_theory_wind[hour] = max_wind - wind_diff * ratio
        else:
            # 从14点到次日1点，线性上升（分两段：14-23，0-1）
            if hour > min_h:
                ratio = (24 - hour + max_h) / (24 - min_h + max_h)
            else:  # hour < max_h
                ratio = (max_h - hour) / (24 - min_h + max_h)
            hour_theory_wind[hour] = min_wind + wind_diff * ratio

# 计算理论风速的平均值，用于归一化系数
avg_theory_wind = sum(hour_theory_wind.values()) / 24
# 生成小时系数（系数 = 小时理论风速 / 理论均值）
hour_coeff = {h: w / avg_theory_wind for h, w in hour_theory_wind.items()}

# 托克逊月度光照强度正午峰值（W/m²）
monthly_light_peak = {
    1: 620, 2: 650, 3: 780, 4: 880, 5: 920, 6: 1020,
    7: 1050, 8: 1030, 9: 850, 10: 750, 11: 680, 12: 600
}

# 各月份日照时段（日出-日落，小时范围）
monthly_daylight = {
    1: (8, 18), 2: (7, 19), 3: (7, 19), 4: (6, 20), 5: (6, 21), 6: (5, 21),
    7: (5, 22), 8: (6, 21), 9: (7, 20), 10: (7, 19), 11: (8, 18), 12: (8, 17)
}

# ===================== 2. 生成逐小时数据 =====================
# 生成2024年全年逐小时时间序列（匹配用户月份数据的时间范围）
start = datetime.datetime(2024, 1, 1, 0, 0)
end = datetime.datetime(2024, 12, 31, 23, 0)
time_range = pd.date_range(start, end, freq='H')

# 批量生成数据
data = []
for dt in time_range:
    date = dt.strftime('%Y-%m-%d')
    time = dt.strftime('%H:%M')
    month = dt.month
    hour = dt.hour

    # 计算风速：月度均值 × 小时系数
    month_wind_avg = monthly_avg_wind[month]
    wind = month_wind_avg * hour_coeff[hour]
    wind = round(wind, 3)  # 保留3位小数

    # 计算光照强度
    daylight_start, daylight_end = monthly_daylight[month]
    if hour < daylight_start or hour >= daylight_end:
        light = 0.0  # 夜间光照为0
    else:
        mid_hour = 12  # 正午小时
        peak_light = monthly_light_peak[month]
        if hour <= mid_hour:
            # 上午：线性上升
            light = peak_light * (hour - daylight_start) / (mid_hour - daylight_start)
        else:
            # 下午：线性下降
            light = peak_light * (daylight_end - hour) / (daylight_end - mid_hour)
        light = round(light, 1)  # 保留1位小数

    data.append([date, time, light, wind])

# ===================== 3. 保存为CSV文件 =====================
df = pd.DataFrame(
    data,
    columns=['日期', '时间', '光照强度(W/m²)', '100m高空风速(m/s)']
)
# 验证月度风速均值是否匹配用户输入
verify_df = df.copy()
verify_df['月份'] = pd.to_datetime(verify_df['日期']).dt.month
monthly_verify = verify_df.groupby('月份')['100m高空风速(m/s)'].mean()
print("=== 月度风速均值验证（应匹配用户输入）===")
for month in range(1, 13):
    print(f"2024年{month}月：计算均值={monthly_verify[month]:.3f}，用户输入={monthly_avg_wind[month]:.3f}")

# 保存文件
df.to_csv('托克逊2024年逐小时气象数据.csv', index=False, encoding='utf-8-sig')
print("\n数据生成完成！文件已保存为：托克逊2024年逐小时气象数据.csv")