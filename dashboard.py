import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import requests
from datetime import datetime

st.set_page_config(page_title="Experience Intelligence Dashboard", layout="wide")

API_BASE = "http://localhost:8000"

st.title("🤖 Agentic Experience Intelligence System")
st.markdown("**AI-Powered Adaptive Feedback Intelligence Platform**")

tab1, tab2, tab3, tab4 = st.tabs(["📝 Generate Survey", "📊 Dashboard", "🔍 Insights", "⚡ Actions"])

with tab1:
    st.header("Generate Adaptive Survey")
    
    business_context = st.text_area(
        "Business Context",
        placeholder="E.g., We want to understand customer satisfaction with our new mobile app features...",
        height=100
    )
    
    survey_type = st.selectbox("Survey Type", ["customer_feedback", "product_feedback", "service_quality", "user_experience"])
    
    if st.button("🚀 Generate Survey", type="primary"):
        if business_context:
            with st.spinner("AI agents generating contextual survey..."):
                try:
                    response = requests.post(
                        f"{API_BASE}/api/survey/generate",
                        json={"business_context": business_context, "survey_type": survey_type}
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        survey = data.get('survey', {})
                        multi_source = data.get('multi_source', {})
                        
                        st.success("✅ Survey generated successfully!")
                        st.subheader(survey.get('title', 'Survey'))
                        st.write(survey.get('description', ''))

                        if multi_source:
                            st.caption(
                                f"Multi-source: {multi_source.get('status', 'unknown')} | "
                                f"feedback={multi_source.get('total_feedback', 0)} | "
                                f"insights={multi_source.get('insight_count', 0)}"
                            )
                        
                        st.info(f"**Survey ID:** `{survey.get('survey_id')}`")
                        
                        st.markdown("### Questions:")
                        for q in survey.get('questions', []):
                            st.markdown(f"**{q.get('id')}. {q.get('question')}**")
                            st.caption(f"Type: {q.get('type')} | Required: {q.get('required')}")
                        
                        if survey.get('context_used'):
                            with st.expander("🧠 Historical Context Used"):
                                st.write(survey.get('context_used'))
                    else:
                        st.error("Failed to generate survey")
                except Exception as e:
                    st.error(f"Error: {str(e)}")
        else:
            st.warning("Please provide business context")

with tab2:
    st.header("Real-Time Intelligence Dashboard")
    
    survey_id_dash = st.text_input("Enter Survey ID for Dashboard", key="dash_survey_id")
    
    if st.button("📈 Load Dashboard"):
        if survey_id_dash:
            with st.spinner("Loading dashboard..."):
                try:
                    response = requests.get(f"{API_BASE}/api/dashboard/{survey_id_dash}")
                    
                    if response.status_code == 200:
                        data = response.json()
                        dashboard = data.get('dashboard', {})
                        
                        col1, col2, col3, col4 = st.columns(4)
                        
                        with col1:
                            st.metric("Total Responses", dashboard.get('total_responses', 0))
                        with col2:
                            sentiment = dashboard.get('overall_sentiment', 0)
                            st.metric("Overall Sentiment", f"{sentiment:.2f}", delta=f"{(sentiment - 0.5) * 100:.1f}%")
                        with col3:
                            rating = dashboard.get('avg_rating')
                            st.metric("Avg Rating", f"{rating:.1f}" if rating else "N/A")
                        with col4:
                            st.metric("Issues Detected", len(dashboard.get('top_issues', [])))
                        
                        col_left, col_right = st.columns(2)
                        
                        with col_left:
                            st.subheader("Sentiment Distribution")
                            sentiment_dist = dashboard.get('sentiment_distribution', {})
                            if sentiment_dist:
                                fig = px.pie(
                                    values=list(sentiment_dist.values()),
                                    names=list(sentiment_dist.keys()),
                                    color_discrete_map={'positive': '#00CC96', 'neutral': '#FFA15A', 'negative': '#EF553B'}
                                )
                                st.plotly_chart(fig, use_container_width=True)
                        
                        with col_right:
                            st.subheader("Category Distribution")
                            category_dist = dashboard.get('category_distribution', {})
                            if category_dist:
                                fig = px.bar(
                                    x=list(category_dist.keys()),
                                    y=list(category_dist.values()),
                                    labels={'x': 'Category', 'y': 'Frequency'}
                                )
                                st.plotly_chart(fig, use_container_width=True)
                        
                        st.subheader("🔥 Top Priority Issues")
                        for idx, issue in enumerate(dashboard.get('top_issues', [])[:5], 1):
                            with st.expander(f"#{idx} {issue.get('issue_theme')} - Priority: {issue.get('priority_score', 0):.2f}"):
                                st.write(f"**Category:** {issue.get('category')}")
                                st.write(f"**Department:** {issue.get('department')}")
                                st.write(f"**Frequency:** {issue.get('frequency')} reports")
                                st.write(f"**Sentiment:** {issue.get('sentiment')}")
                    else:
                        st.error("Failed to load dashboard")
                except Exception as e:
                    st.error(f"Error: {str(e)}")

with tab3:
    st.header("AI-Extracted Insights")
    
    survey_id_insights = st.text_input("Enter Survey ID for Insights", key="insights_survey_id")
    
    if st.button("🔍 Extract Insights"):
        if survey_id_insights:
            with st.spinner("AI agents analyzing feedback..."):
                try:
                    response = requests.get(f"{API_BASE}/api/insights/{survey_id_insights}")
                    
                    if response.status_code == 200:
                        data = response.json()
                        insights = data.get('insights', {})
                        
                        st.success(f"✅ Analyzed {insights.get('total_responses', 0)} responses")
                        
                        for insight in insights.get('insights', []):
                            priority_color = "🔴" if insight.get('priority_score', 0) > 0.7 else "🟡" if insight.get('priority_score', 0) > 0.4 else "🟢"
                            
                            with st.container():
                                st.markdown(f"### {priority_color} {insight.get('issue_theme')}")
                                
                                col1, col2, col3 = st.columns(3)
                                with col1:
                                    st.metric("Priority", f"{insight.get('priority_score', 0):.2f}")
                                with col2:
                                    st.metric("Frequency", insight.get('frequency', 0))
                                with col3:
                                    st.metric("Sentiment", insight.get('sentiment', 'neutral'))
                                
                                st.write(f"**Category:** {insight.get('category')}")
                                st.write(f"**Department:** {insight.get('department')}")
                                
                                with st.expander("Sample Responses"):
                                    for sample in insight.get('sample_responses', []):
                                        st.write(f"- {sample}")
                                
                                st.divider()
                    else:
                        st.error("Failed to extract insights")
                except Exception as e:
                    st.error(f"Error: {str(e)}")

with tab4:
    st.header("AI-Generated Actions")
    
    survey_id_actions = st.text_input("Enter Survey ID for Actions", key="actions_survey_id")
    
    if st.button("⚡ Generate Actions"):
        if survey_id_actions:
            with st.spinner("AI reasoning about actions..."):
                try:
                    response = requests.get(f"{API_BASE}/api/actions/{survey_id_actions}")
                    
                    if response.status_code == 200:
                        data = response.json()
                        actions = data.get('actions', [])
                        
                        st.success(f"✅ Generated {len(actions)} actionable recommendations")
                        
                        for idx, action in enumerate(actions, 1):
                            with st.expander(f"Action #{idx} - {action.get('department')} - Priority: {action.get('priority', 'medium').upper()}"):
                                st.markdown(f"**Root Cause:** {action.get('root_cause')}")
                                
                                st.markdown("**Recommendations:**")
                                for rec in action.get('recommendations', []):
                                    st.write(f"✓ {rec}")
                                
                                st.markdown(f"**Expected Impact:** {action.get('expected_impact')}")
                                st.markdown(f"**Timeline:** {action.get('timeline')}")
                                
                                if action.get('jira_ticket'):
                                    st.info(f"🎫 Jira Ticket: {action.get('jira_ticket')}")
                    else:
                        st.error("Failed to generate actions")
                except Exception as e:
                    st.error(f"Error: {str(e)}")

st.sidebar.header("🧠 System Intelligence")

if st.sidebar.button("View Recurring Patterns"):
    try:
        response = requests.get(f"{API_BASE}/api/patterns/recurring")
        if response.status_code == 200:
            patterns = response.json().get('patterns', [])
            st.sidebar.write(f"**{len(patterns)} recurring patterns detected**")
            for pattern in patterns[:5]:
                st.sidebar.write(f"- {pattern.get('_id')} ({pattern.get('count')} times)")
    except:
        st.sidebar.error("Failed to load patterns")

st.sidebar.markdown("---")
st.sidebar.markdown("**Powered by:**")
st.sidebar.markdown("- 🤖 LangGraph Multi-Agent System")
st.sidebar.markdown("- 🧠 Gemini API (Survey Gen)")
st.sidebar.markdown("- 💡 Grok API (Action Reasoning)")
st.sidebar.markdown("- 📊 K-Means Clustering")
st.sidebar.markdown("- 🗄️ MongoDB Memory Layer")
