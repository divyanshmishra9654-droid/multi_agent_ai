from flask import Flask, render_template, request, jsonify
from agents import MultiAgentSystem
from datetime import datetime
from uuid import uuid4
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)

app = Flask(__name__)
app.config['SECRET_KEY'] = 'multi-agent-secret-key'

# Initialize Multi-Agent System
multi_agent = MultiAgentSystem()

# In-memory chat storage (you can replace with SQLite/database later)
chats = {}  # {chat_id: [{"sender": "user/ai", "message": "...", "timestamp": "..."}]}
chat_titles = {}  # {chat_id: "Chat Title"}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/ask', methods=['POST'])
def ask():
    """Process AI query with chat history support"""
    try:
        data = request.get_json()
        if not data or 'query' not in data:
            return jsonify({'error': 'No query provided'}), 400
        
        query = data['query'].strip()
        chat_id = data.get('chat_id')
        
        if not query:
            return jsonify({'error': 'Empty query'}), 400
        
        # Create new chat if no chat_id provided
        if not chat_id:
            chat_id = str(uuid4())
            chats[chat_id] = []
            # Create title from first few words of query
            title_words = query.split()[:4]
            chat_titles[chat_id] = ' '.join(title_words) + ('...' if len(query.split()) > 4 else '')
        
        # Save user message to chat history
        user_message = {
            "sender": "user",
            "message": query,
            "timestamp": datetime.now().isoformat()
        }
        chats.setdefault(chat_id, []).append(user_message)
        
        print(f"Received query: {query}")
        print(f"Chat ID: {chat_id}")
        
        # Get AI response from multi-agent system
        result = multi_agent.get_best_response(query)
        
        # Save AI response to chat history
        ai_message = {
            "sender": "ai",
            "message": result['best_response'],
            "timestamp": datetime.now().isoformat()
        }
        chats[chat_id].append(ai_message)
        
        print(f"Returning result: {result}")
        
        # Add chat_id to response for frontend
        result['chat_id'] = chat_id
        
        return jsonify(result)
        
    except Exception as e:
        print(f"Error processing request: {str(e)}")
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/chats', methods=['POST'])
def create_chat():
    """Create new chat session"""
    try:
        data = request.get_json() or {}
        title = data.get('title', f'New Chat {datetime.now().strftime("%H:%M")}')
        
        chat_id = str(uuid4())
        chats[chat_id] = []
        chat_titles[chat_id] = title
        
        return jsonify({
            'chat_id': chat_id,
            'title': title,
            'success': True
        })
        
    except Exception as e:
        print(f"Error creating chat: {str(e)}")
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/chats/<chat_id>/messages', methods=['GET'])
def get_messages(chat_id):
    """Get all messages for a specific chat"""
    try:
        messages = chats.get(chat_id, [])
        
        return jsonify({
            'messages': messages,
            'success': True,
            'chat_id': chat_id,
            'title': chat_titles.get(chat_id, 'Unknown Chat')
        })
        
    except Exception as e:
        print(f"Error getting messages: {str(e)}")
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/chats', methods=['GET'])
def get_all_chats():
    """Get list of all chats (optional endpoint)"""
    try:
        chat_list = []
        for chat_id, messages in chats.items():
            if messages:  # Only include chats with messages
                last_message_time = messages[-1]['timestamp']
                chat_list.append({
                    'chat_id': chat_id,
                    'title': chat_titles.get(chat_id, 'Unknown Chat'),
                    'message_count': len(messages),
                    'last_message_time': last_message_time
                })
        
        # Sort by last message time (newest first)
        chat_list.sort(key=lambda x: x['last_message_time'], reverse=True)
        
        return jsonify({
            'chats': chat_list,
            'success': True
        })
        
    except Exception as e:
        print(f"Error getting chats: {str(e)}")
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'agents': 5,
        'active_chats': len(chats),
        'system': 'Multi-Agent AI System'
    })

@app.route('/system/stats')
def system_stats():
    """System statistics endpoint"""
    total_messages = sum(len(messages) for messages in chats.values())
    
    return jsonify({
        'total_chats': len(chats),
        'total_messages': total_messages,
        'agents_active': 5,
        'system_status': 'Online'
    })

if __name__ == '__main__':
    print("🚀 Starting SKSP")
    print("=" * 50)
    print("🤖 Agents: 100 specialized AI agents")
    print("💬 Features: Chat history, intelligent voting")
    print("🌐 Access: http://localhost:5000")
    print("=" * 50)
    app.run(host='0.0.0.0', port=5000, debug=True)

