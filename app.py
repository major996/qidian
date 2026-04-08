import streamlit as st
import pandas as pd
import os
import time
from crawler import crawl_all_novels
from recommender import QidianRecommender

# 页面配置
st.set_page_config(
    page_title="起点读书评分推荐工具",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义CSS
st.markdown("""
<style>
.novel-card {
    border: 1px solid #e0e0e0;
    border-radius: 10px;
    padding: 15px;
    margin-bottom: 15px;
    background-color: #fafafa;
}
.novel-title {
    font-size: 18px;
    font-weight: bold;
    color: #1a1a1a;
    margin-bottom: 5px;
}
.novel-info {
    font-size: 14px;
    color: #666;
    margin-bottom: 10px;
}
.rating {
    color: #ff9500;
    font-weight: bold;
}
.read-count {
    color: #007aff;
}
</style>
""", unsafe_allow_html=True)

# 初始化session state
if 'user_ratings' not in st.session_state:
    st.session_state.user_ratings = {}
if 'recommender' not in st.session_state:
    st.session_state.recommender = None
if 'novels_df' not in st.session_state:
    st.session_state.novels_df = None

# 加载数据
@st.cache_resource
def load_recommender():
    if os.path.exists('novels.csv'):
        try:
            recommender = QidianRecommender()
            return recommender
        except Exception as e:
            st.error(f"加载数据失败: {e}")
            return None
    return None

# 检查数据是否存在
data_exists = os.path.exists('novels.csv')

if data_exists and st.session_state.recommender is None:
    st.session_state.recommender = load_recommender()
    st.session_state.novels_df = st.session_state.recommender.df

# 标题
st.title("📚 起点读书评分推荐工具")
st.markdown("基于起点中文网的书籍数据，为您推荐高分优质小说，解决书荒烦恼！")

# 侧边栏
with st.sidebar:
    st.header("功能导航")
    page = st.radio(
        "选择功能",
        ["首页-热门推荐", "相似小说推荐", "个性化推荐", "筛选找书", "更新数据"]
    )
    
    if st.session_state.novels_df is not None:
        st.markdown("---")
        st.subheader("数据统计")
        st.write(f"已加载小说: {len(st.session_state.novels_df)} 本")
        st.write(f"平均评分: {st.session_state.novels_df['rating'].mean():.2f}")
        st.write(f"分类数量: {st.session_state.novels_df['category'].nunique()}")

# 不同页面的逻辑
if page == "首页-热门推荐":
    st.header("🔥 热门高分小说推荐")
    st.markdown("为您筛选出起点平台评分最高的热门小说，解决书荒首选！")
    
    if st.session_state.recommender is None:
        st.warning("暂无数据，请先在侧边栏选择「更新数据」爬取起点最新书籍数据！")
    else:
        # 筛选条件
        col1, col2 = st.columns(2)
        with col1:
            min_rating = st.slider("最低评分", 0.0, 10.0, 8.0, 0.1)
        with col2:
            top_n = st.slider("推荐数量", 5, 20, 10)
        
        # 获取推荐
        recommendations = st.session_state.recommender.get_hot_recommendations(top_n=top_n, min_rating=min_rating)
        
        # 展示小说卡片
        cols = st.columns(2)
        for idx, (_, row) in enumerate(recommendations.iterrows()):
            with cols[idx % 2]:
                with st.container():
                    st.markdown('<div class="novel-card">', unsafe_allow_html=True)
                    col_img, col_info = st.columns([1, 3])
                    with col_img:
                        if row['cover']:
                            st.image(row['cover'], width=80)
                        else:
                            st.write("暂无封面")
                    with col_info:
                        st.markdown(f'<div class="novel-title">{row["title"]}</div>', unsafe_allow_html=True)
                        st.markdown(f'<div class="novel-info">作者: {row["author"]} | 分类: {row["category"]}</div>', unsafe_allow_html=True)
                        st.markdown(f'<div class="novel-info"><span class="rating">评分: {row["rating"]}</span> | <span class="read-count">月阅读: {row["monthly_read"]//10000}万</span></div>', unsafe_allow_html=True)
                        with st.expander("查看简介"):
                            st.write(row['intro'])
                    st.markdown('</div>', unsafe_allow_html=True)

elif page == "相似小说推荐":
    st.header("🔍 相似小说推荐")
    st.markdown("选择一本您喜欢的小说，为您推荐同类型的高分作品！")
    
    if st.session_state.recommender is None:
        st.warning("暂无数据，请先在侧边栏选择「更新数据」爬取起点最新书籍数据！")
    else:
        # 选择小说
        novel_list = st.session_state.novels_df['title'] + ' - ' + st.session_state.novels_df['author']
        selected_novel = st.selectbox("选择您喜欢的小说", novel_list)
        
        if selected_novel:
            # 获取小说索引
            idx = novel_list[novel_list == selected_novel].index[0]
            novel_info = st.session_state.novels_df.iloc[idx]
            
            # 展示选中的小说
            st.subheader("您选择的小说")
            col_img, col_info = st.columns([1, 3])
            with col_img:
                if novel_info['cover']:
                    st.image(novel_info['cover'], width=120)
            with col_info:
                st.write(f"**书名**: {novel_info['title']}")
                st.write(f"**作者**: {novel_info['author']}")
                st.write(f"**分类**: {novel_info['category']}")
                st.write(f"**评分**: {novel_info['rating']}")
                st.write(f"**标签**: {novel_info['tags']}")
            
            # 获取相似推荐
            if st.button("获取相似推荐"):
                with st.spinner("正在为您推荐相似小说..."):
                    similar_novels = st.session_state.recommender.get_similar_novels(idx, top_n=6)
                
                st.subheader("为您推荐的相似小说")
                cols = st.columns(2)
                for s_idx, (_, row) in enumerate(similar_novels.iterrows()):
                    with cols[s_idx % 2]:
                        with st.container():
                            st.markdown('<div class="novel-card">', unsafe_allow_html=True)
                            col_s_img, col_s_info = st.columns([1, 3])
                            with col_s_img:
                                if row['cover']:
                                    st.image(row['cover'], width=80)
                            with col_s_info:
                                st.markdown(f'<div class="novel-title">{row["title"]}</div>', unsafe_allow_html=True)
                                st.markdown(f'<div class="novel-info">作者: {row["author"]} | 分类: {row["category"]}</div>', unsafe_allow_html=True)
                                st.markdown(f'<div class="novel-info"><span class="rating">评分: {row["rating"]}</span> | 相似度: {row["similarity"]:.2f}</div>', unsafe_allow_html=True)
                                with st.expander("查看简介"):
                                    st.write(row['intro'])
                            st.markdown('</div>', unsafe_allow_html=True)

elif page == "个性化推荐":
    st.header("✨ 个性化推荐")
    st.markdown("给您看过的小说打分，我们将为您生成专属的推荐列表！")
    
    if st.session_state.recommender is None:
        st.warning("暂无数据，请先在侧边栏选择「更新数据」爬取起点最新书籍数据！")
    else:
        # 添加评分
        st.subheader("添加您的评分")
        col1, col2, col3 = st.columns(3)
        with col1:
            novel_list = st.session_state.novels_df['title'] + ' - ' + st.session_state.novels_df['author']
            selected_novel = st.selectbox("选择您看过的小说", novel_list)
        with col2:
            rating = st.slider("您的评分(1-10)", 1, 10, 8)
        with col3:
            if st.button("添加评分"):
                idx = novel_list[novel_list == selected_novel].index[0]
                st.session_state.user_ratings[idx] = rating
                st.success(f"已添加评分: {selected_novel} - {rating}分")
        
        # 展示已添加的评分
        if st.session_state.user_ratings:
            st.subheader("您的评分记录")
            rating_data = []
            for idx, r in st.session_state.user_ratings.items():
                novel = st.session_state.novels_df.iloc[idx]
                rating_data.append({
                    '书名': novel['title'],
                    '作者': novel['author'],
                    '您的评分': r
                })
            rating_df = pd.DataFrame(rating_data)
            st.dataframe(rating_df, use_container_width=True)
            
            if st.button("生成个性化推荐"):
                with st.spinner("正在为您生成专属推荐..."):
                    recommendations = st.session_state.recommender.user_based_recommendation(
                        st.session_state.user_ratings, top_n=8
                    )
                
                st.subheader("为您定制的推荐列表")
                cols = st.columns(2)
                for idx, (_, row) in enumerate(recommendations.iterrows()):
                    with cols[idx % 2]:
                        with st.container():
                            st.markdown('<div class="novel-card">', unsafe_allow_html=True)
                            col_img, col_info = st.columns([1, 3])
                            with col_img:
                                if row['cover']:
                                    st.image(row['cover'], width=80)
                            with col_info:
                                st.markdown(f'<div class="novel-title">{row["title"]}</div>', unsafe_allow_html=True)
                                st.markdown(f'<div class="novel-info">作者: {row["author"]} | 分类: {row["category"]}</div>', unsafe_allow_html=True)
                                st.markdown(f'<div class="novel-info"><span class="rating">评分: {row["rating"]}</span> | 匹配度: {row["match_score"]:.2f}</div>', unsafe_allow_html=True)
                                with st.expander("查看简介"):
                                    st.write(row['intro'])
                            st.markdown('</div>', unsafe_allow_html=True)
            
            if st.button("清空评分记录"):
                st.session_state.user_ratings = {}
                st.experimental_rerun()
        else:
            st.info("请先添加至少1个您看过的小说的评分，才能生成个性化推荐哦~")

elif page == "筛选找书":
    st.header("🔎 筛选找书")
    st.markdown("根据您的需求，筛选出符合条件的高分小说！")
    
    if st.session_state.recommender is None:
        st.warning("暂无数据，请先在侧边栏选择「更新数据」爬取起点最新书籍数据！")
    else:
        # 筛选条件
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            categories = ['全部'] + list(st.session_state.novels_df['category'].unique())
            category = st.selectbox("选择分类", categories)
        with col2:
            min_rating = st.slider("最低评分", 0.0, 10.0, 7.0, 0.1)
        with col3:
            min_read = st.slider("最低月阅读量(万)", 0, 100, 10) * 10000
        with col4:
            limit = st.slider("显示数量", 10, 50, 20)
        
        # 筛选
        filtered = st.session_state.recommender.filter_novels(
            category=category,
            min_rating=min_rating,
            min_read=min_read
        )
        filtered = filtered.head(limit)
        
        st.write(f"共找到 {len(filtered)} 本符合条件的小说")
        
        # 展示
        cols = st.columns(2)
        for idx, (_, row) in enumerate(filtered.iterrows()):
            with cols[idx % 2]:
                with st.container():
                    st.markdown('<div class="novel-card">', unsafe_allow_html=True)
                    col_img, col_info = st.columns([1, 3])
                    with col_img:
                        if row['cover']:
                            st.image(row['cover'], width=80)
                    with col_info:
                        st.markdown(f'<div class="novel-title">{row["title"]}</div>', unsafe_allow_html=True)
                        st.markdown(f'<div class="novel-info">作者: {row["author"]} | 分类: {row["category"]}</div>', unsafe_allow_html=True)
                        st.markdown(f'<div class="novel-info"><span class="rating">评分: {row["rating"]}</span> | <span class="read-count">月阅读: {row["monthly_read"]//10000}万</span></div>', unsafe_allow_html=True)
                        with st.expander("查看简介"):
                            st.write(row['intro'])
                    st.markdown('</div>', unsafe_allow_html=True)

elif page == "更新数据":
    st.header("🔄 更新数据")
    st.markdown("爬取起点中文网最新的小说数据，获取最新的评分和热度信息！")
    
    st.warning("注意：爬取过程需要几分钟，请耐心等待，请勿关闭页面！")
    
    if st.button("开始爬取最新数据"):
        with st.spinner("正在爬取起点中文网数据..."):
            try:
                df = crawl_all_novels()
                st.success(f"爬取完成！共获取了 {len(df)} 本小说的最新数据！")
                # 重新加载推荐器
                st.session_state.recommender = QidianRecommender()
                st.session_state.novels_df = st.session_state.recommender.df
                # 清空缓存
                load_recommender.clear()
                st.experimental_rerun()
            except Exception as e:
                st.error(f"爬取失败: {e}")
                st.info("如果爬取失败，可能是起点网站反爬限制，请稍后再试，或者使用已有的数据文件。")

# 页脚
st.markdown("---")
st.markdown("📖 起点读书评分推荐工具 | 仅用于学习交流，数据来源于起点中文网")
