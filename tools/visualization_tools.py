import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend

import matplotlib.pyplot as plt
import io
import base64
from typing import List, Dict
import numpy as np


class VisualizationTools:
    """Tools for generating visual progress reports"""
    
    @staticmethod
    def generate_progress_chart(session_history: List[Dict]) -> str:
        """Generate a progress chart and return as base64 image"""
        
        if not session_history:
            return None
        
        # Extract data
        questions = list(range(1, len(session_history) + 1))
        correct = [1 if ans['is_correct'] else 0 for ans in session_history]
        
        # Calculate rolling average
        window_size = min(5, len(correct))
        rolling_avg = np.convolve(correct, np.ones(window_size)/window_size, mode='valid')
        
        # Create figure
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # Plot individual answers
        colors = ['green' if c else 'red' for c in correct]
        ax.scatter(questions, correct, c=colors, s=100, alpha=0.6, label='Answers')
        
        # Plot rolling average
        if len(rolling_avg) > 0:
            ax.plot(
                range(window_size, len(questions) + 1),
                rolling_avg,
                'b-',
                linewidth=2,
                label=f'{window_size}-Question Average'
            )
        
        ax.set_xlabel('Question Number', fontsize=12)
        ax.set_ylabel('Correct (1) / Incorrect (0)', fontsize=12)
        ax.set_title('Learning Progress', fontsize=14, fontweight='bold')
        ax.set_ylim(-0.1, 1.1)
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # Convert to base64
        buffer = io.BytesIO()
        plt.savefig(buffer, format='png', bbox_inches='tight')
        buffer.seek(0)
        image_base64 = base64.b64encode(buffer.read()).decode()
        plt.close()
        
        return f"data:image/png;base64,{image_base64}"
    
    @staticmethod
    def generate_level_progression_chart(memory_data: List[Dict]) -> str:
        """Generate chart showing level progression over time"""
        
        if not memory_data:
            return None
        
        # Extract data
        dates = [entry['date'] for entry in memory_data]
        levels = [entry['level'] for entry in memory_data]
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        ax.plot(range(len(dates)), levels, 'bo-', linewidth=2, markersize=8)
        ax.fill_between(range(len(dates)), levels, alpha=0.3)
        
        ax.set_xlabel('Session', fontsize=12)
        ax.set_ylabel('Level', fontsize=12)
        ax.set_title('Level Progression Over Time', fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3)
        
        # Convert to base64
        buffer = io.BytesIO()
        plt.savefig(buffer, format='png', bbox_inches='tight')
        buffer.seek(0)
        image_base64 = base64.b64encode(buffer.read()).decode()
        plt.close()
        
        return f"data:image/png;base64,{image_base64}"