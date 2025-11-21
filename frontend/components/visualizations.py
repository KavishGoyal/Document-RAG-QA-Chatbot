"""
Visualization components for analytics and insights
Provides charts and graphs for system metrics
"""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from typing import Dict, List
import pandas as pd


class VisualizationComponent:
    """Component for data visualizations"""
    
    def __init__(self):
        self.color_scheme = {
            'primary': '#1f77b4',
            'secondary': '#ff7f0e',
            'success': '#2ca02c',
            'warning': '#d62728',
            'info': '#9467bd'
        }
    
    def render_category_distribution(self, categories: Dict):
        """Render pie chart of document categories"""
        if not categories:
            st.info("No category data available")
            return
        
        fig = go.Figure(data=[go.Pie(
            labels=list(categories.keys()),
            values=list(categories.values()),
            hole=0.3,
            marker=dict(
                colors=px.colors.qualitative.Set3
            )
        )])
        
        fig.update_layout(
            title="Document Distribution by Category",
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def render_query_trends(self, queries: List[Dict]):
        """Render line chart of query trends over time"""
        if not queries:
            st.info("No query data available")
            return
        
        # Convert to DataFrame
        df = pd.DataFrame(queries)
        
        if 'created_at' not in df.columns:
            return
        
        # Parse dates and group by date
        df['date'] = pd.to_datetime(df['created_at']).dt.date
        daily_counts = df.groupby('date').size().reset_index(name='count')
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=daily_counts['date'],
            y=daily_counts['count'],
            mode='lines+markers',
            name='Queries',
            line=dict(color=self.color_scheme['primary'], width=2),
            marker=dict(size=8)
        ))
        
        fig.update_layout(
            title="Query Trends Over Time",
            xaxis_title="Date",
            yaxis_title="Number of Queries",
            height=400,
            hovermode='x unified'
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def render_confidence_distribution(self, queries: List[Dict]):
        """Render histogram of confidence scores"""
        if not queries:
            st.info("No confidence data available")
            return
        
        # Extract confidence scores
        scores = [q.get('confidence_score', 0) for q in queries if q.get('confidence_score')]
        
        if not scores:
            return
        
        fig = go.Figure(data=[go.Histogram(
            x=scores,
            nbinsx=20,
            marker=dict(
                color=self.color_scheme['success'],
                line=dict(color='white', width=1)
            )
        )])
        
        fig.update_layout(
            title="Confidence Score Distribution",
            xaxis_title="Confidence Score",
            yaxis_title="Frequency",
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def render_processing_metrics(self, documents: List[Dict]):
        """Render bar chart of processing metrics"""
        if not documents:
            st.info("No processing data available")
            return
        
        # Count by status
        status_counts = {}
        for doc in documents:
            status = doc.get('processed', 'unknown')
            status_counts[status] = status_counts.get(status, 0) + 1
        
        fig = go.Figure(data=[go.Bar(
            x=list(status_counts.keys()),
            y=list(status_counts.values()),
            marker=dict(
                color=[
                    self.color_scheme['success'] if s == 'completed'
                    else self.color_scheme['warning'] if s == 'pending'
                    else self.color_scheme['info']
                    for s in status_counts.keys()
                ]
            )
        )])
        
        fig.update_layout(
            title="Document Processing Status",
            xaxis_title="Status",
            yaxis_title="Count",
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def render_metrics_grid(self, metrics: Dict):
        """Render grid of key metrics"""
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            self._render_metric_card(
                "Total Documents",
                metrics.get('total_documents', 0),
                "📚",
                self.color_scheme['primary']
            )
        
        with col2:
            self._render_metric_card(
                "Total Chunks",
                metrics.get('total_chunks', 0),
                "🔖",
                self.color_scheme['secondary']
            )
        
        with col3:
            self._render_metric_card(
                "Total Queries",
                metrics.get('total_queries', 0),
                "💬",
                self.color_scheme['success']
            )
        
        with col4:
            avg_confidence = metrics.get('avg_confidence', 0)
            self._render_metric_card(
                "Avg Confidence",
                f"{avg_confidence:.0%}",
                "📊",
                self.color_scheme['info']
            )
    
    def _render_metric_card(self, title: str, value, icon: str, color: str):
        """Render a single metric card"""
        st.markdown(f"""
        <div style='
            padding: 1.5rem;
            border-radius: 10px;
            background: linear-gradient(135deg, {color}22 0%, {color}11 100%);
            border-left: 4px solid {color};
            text-align: center;
        '>
            <div style='font-size: 2.5rem; margin-bottom: 0.5rem;'>{icon}</div>
            <div style='font-size: 2rem; font-weight: bold; color: {color};'>{value}</div>
            <div style='color: #666; font-size: 0.9rem;'>{title}</div>
        </div>
        """, unsafe_allow_html=True)
    
    def render_category_performance(self, data: List[Dict]):
        """Render category-wise performance metrics"""
        if not data:
            st.info("No performance data available")
            return
        
        # Group by category
        category_stats = {}
        for item in data:
            cat = item.get('category', 'unknown')
            if cat not in category_stats:
                category_stats[cat] = {'count': 0, 'avg_confidence': []}
            
            category_stats[cat]['count'] += 1
            if 'confidence_score' in item:
                category_stats[cat]['avg_confidence'].append(item['confidence_score'])
        
        # Calculate averages
        categories = []
        counts = []
        avg_scores = []
        
        for cat, stats in category_stats.items():
            categories.append(cat)
            counts.append(stats['count'])
            avg = sum(stats['avg_confidence']) / len(stats['avg_confidence']) if stats['avg_confidence'] else 0
            avg_scores.append(avg)
        
        # Create grouped bar chart
        fig = go.Figure()
        
        fig.add_trace(go.Bar(
            name='Query Count',
            x=categories,
            y=counts,
            marker_color=self.color_scheme['primary']
        ))
        
        fig.add_trace(go.Bar(
            name='Avg Confidence',
            x=categories,
            y=[s * 100 for s in avg_scores],
            marker_color=self.color_scheme['success']
        ))
        
        fig.update_layout(
            title="Category-wise Performance",
            xaxis_title="Category",
            yaxis_title="Value",
            barmode='group',
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def render_timeline_chart(self, events: List[Dict]):
        """Render timeline of events"""
        if not events:
            st.info("No timeline data available")
            return
        
        df = pd.DataFrame(events)
        
        if 'timestamp' not in df.columns or 'event' not in df.columns:
            return
        
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        fig = px.scatter(
            df,
            x='timestamp',
            y='event',
            color='event',
            size_max=10,
            title="System Events Timeline"
        )
        
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    def render_heatmap(self, data: pd.DataFrame, title: str = "Activity Heatmap"):
        """Render activity heatmap"""
        if data.empty:
            st.info("No heatmap data available")
            return
        
        fig = go.Figure(data=go.Heatmap(
            z=data.values,
            x=data.columns,
            y=data.index,
            colorscale='Viridis'
        ))
        
        fig.update_layout(
            title=title,
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def render_gauge_chart(
        self,
        value: float,
        title: str,
        max_value: float = 100
    ):
        """Render gauge chart for single metric"""
        fig = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=value,
            domain={'x': [0, 1], 'y': [0, 1]},
            title={'text': title},
            delta={'reference': max_value * 0.8},
            gauge={
                'axis': {'range': [None, max_value]},
                'bar': {'color': self.color_scheme['primary']},
                'steps': [
                    {'range': [0, max_value * 0.5], 'color': "lightgray"},
                    {'range': [max_value * 0.5, max_value * 0.8], 'color': "gray"}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': max_value * 0.9
                }
            }
        ))
        
        fig.update_layout(height=300)
        st.plotly_chart(fig, use_container_width=True)
    
    def render_comparison_chart(self, data: Dict):
        """Render comparison chart"""
        fig = go.Figure()
        
        for key, values in data.items():
            fig.add_trace(go.Box(
                y=values,
                name=key,
                boxmean='sd'
            ))
        
        fig.update_layout(
            title="Performance Comparison",
            yaxis_title="Value",
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)


# Global visualization component instance
viz_component = VisualizationComponent()