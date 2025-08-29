import requests
import random
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
from bs4 import BeautifulSoup
from config import Config

class MultiAgentSystem:
    def __init__(self):
        self.config = Config()
        print("🤖 Multi-Agent System initialized with 100 agents")
        
    def is_content_safe(self, text):
        """Comprehensive bad word and inappropriate content filter"""
        if not text or len(text) < 5:
            return False
            
        text_lower = text.lower()
        
        # Comprehensive bad words list
        bad_words = [
            # Explicit/Sexual content
            'porn', 'sex', 'nude', 'naked', 'explicit', 'nsfw', 'xxx', 'erotic',
            'penis', 'vagina', 'breast', 'orgasm', 'masturbate', 'intercourse',
            
            # Violence/Harmful content  
            'kill', 'murder', 'death', 'violence', 'bomb', 'weapon', 'gun',
            'shoot', 'stab', 'torture', 'suicide', 'rape', 'assault',
            
            # Drugs/Substances
            'drug', 'cocaine', 'heroin', 'meth', 'marijuana', 'weed', 'crack',
            'alcohol', 'drunk', 'high', 'overdose',
            
            # Profanity/Offensive language
            'fuck', 'shit', 'bitch', 'bastard', 'damn', 'hell', 'ass', 'dick',
            'pussy', 'cunt', 'whore', 'slut', 'nigger', 'faggot',
            
            # Hate speech
            'hate', 'racist', 'nazi', 'terror', 'discrimination', 'supremacy'
        ]
        
        # Check for bad words
        for word in bad_words:
            if word in text_lower:
                return False
                
        # Check for spam/forum indicators that often contain inappropriate content
        spam_indicators = ['click here', 'buy now', 'free download', 'members only', 
                          'adult content', 'mature audience', 'viewer discretion']
        
        spam_count = sum(1 for indicator in spam_indicators if indicator in text_lower)
        if spam_count > 1:
            return False
            
        return True

    def extract_quality_content(self, text, query, max_sentences=3):
        """Extract high-quality, medium-length content from text"""
        if not text or not self.is_content_safe(text):
            return []

        # Clean and normalize text
        text = re.sub(r'\s+', ' ', text.strip())
        
        # Split into sentences with good length
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if 25 <= len(s.strip()) <= 160]
        
        if not sentences:
            return []

        # Filter safe sentences
        safe_sentences = [s for s in sentences if self.is_content_safe(s)]
        
        if not safe_sentences:
            return []

        # Score sentences for quality and relevance
        query_words = set(query.lower().split())
        scored_sentences = []

        for sentence in safe_sentences:
            score = 0
            sentence_lower = sentence.lower()
            sentence_words = set(sentence_lower.split())

            # High priority: Direct, informative answers
            if any(pattern in sentence_lower for pattern in [
                'is the largest', 'is the biggest', 'is the most', 'is defined as', 
                'is known as', 'is called', 'refers to', 'means that', 'is considered',
                'according to', 'research shows', 'studies indicate'
            ]):
                score += 50

            # Query relevance scoring
            overlap = len(query_words.intersection(sentence_words))
            if overlap > 0:
                score += overlap * 15

            # Quality indicators
            if any(pattern in sentence_lower for pattern in [
                ' is ', ' are ', ' was ', ' were ', ' contains ', ' measures ',
                ' located ', ' discovered ', ' found ', ' consists of'
            ]):
                score += 15

            # Authority indicators
            if any(word in sentence_lower for word in [
                'research', 'study', 'scientist', 'university', 'professor',
                'published', 'journal', 'official', 'government', 'expert'
            ]):
                score += 12

            # Specificity bonus (numbers, proper nouns)
            if re.search(r'\d+', sentence):
                score += 10
            if re.search(r'[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*', sentence):
                score += 8

            # Length preference (medium sentences)
            length = len(sentence)
            if 50 <= length <= 120:
                score += 15
            elif 25 <= length < 50:
                score += 8

            # Penalize vague/uncertain language
            if any(word in sentence_lower for word in [
                'might', 'could', 'possibly', 'maybe', 'unclear', 'unknown'
            ]):
                score -= 10

            if score > 8:  # Reasonable threshold
                scored_sentences.append((sentence, score))

        if not scored_sentences:
            return []

        # Sort and select best sentences, avoiding duplicates
        scored_sentences.sort(key=lambda x: x[1], reverse=True)
        
        selected_sentences = []
        used_keywords = set()
        
        for sentence, score in scored_sentences:
            sentence_keywords = set(sentence.lower().split())
            overlap_ratio = len(sentence_keywords.intersection(used_keywords)) / len(sentence_keywords) if sentence_keywords else 1
            
            if overlap_ratio < 0.6:  # Less than 60% overlap
                selected_sentences.append(sentence)
                used_keywords.update(sentence_keywords)
                if len(selected_sentences) >= max_sentences:
                    break

        return selected_sentences

    def format_medium_answer(self, sentences, query):
        """Format sentences into well-structured medium-length answer"""
        if not sentences:
            return None

        if len(sentences) == 1:
            return sentences[0] + "."

        # Create well-structured answer
        if len(sentences) == 2:
            return sentences[0] + ". " + sentences[1] + "."
        else:
            # Use up to 3 sentences for optimal medium length
            return sentences[0] + ". " + sentences[1] + ". " + sentences[2] + "."

    def scrape_page_content(self, url, query, timeout=8):
        """Scrape additional content from web pages"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            response = requests.get(url, headers=headers, timeout=timeout)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            # Remove unwanted elements
            for element in soup(['script', 'style', 'nav', 'header', 'footer', 'aside', 'form']):
                element.decompose()

            # Extract main content
            main_content = ""
            content_selectors = ['main', 'article', '.content', '#content', '.post-content']
            
            for selector in content_selectors:
                content_elem = soup.select_one(selector)
                if content_elem:
                    main_content = content_elem.get_text(separator=' ', strip=True)
                    break

            if not main_content:
                main_content = soup.get_text(separator=' ', strip=True)

            return self.extract_quality_content(main_content, query, max_sentences=2)

        except Exception:
            return []

    def agent1_serpapi_comprehensive(self, query):
        """Agent 1: Comprehensive SerpAPI Search - All Web Sources"""
        try:
            params = {
                'api_key': self.config.SERPAI_API_KEY,
                'q': query,
                'engine': 'google',
                'num': 8  # Get more results
            }
            response = requests.get('https://serpapi.com/search.json', params=params, timeout=15)
            data = response.json()

            all_content = []

            # Priority 1: Answer Box (usually most accurate)
            if 'answer_box' in data:
                ab = data['answer_box']
                if 'answer' in ab and self.is_content_safe(ab['answer']):
                    all_content.extend(self.extract_quality_content(ab['answer'], query, 2))
                if 'snippet' in ab and self.is_content_safe(ab['snippet']):
                    all_content.extend(self.extract_quality_content(ab['snippet'], query, 2))

            # Priority 2: Knowledge Graph (Wikipedia/official sources)
            if 'knowledge_graph' in data:
                kg = data['knowledge_graph']
                if 'description' in kg and self.is_content_safe(kg['description']):
                    all_content.extend(self.extract_quality_content(kg['description'], query, 2))

            # Priority 3: Featured Snippet
            if 'featured_snippet' in data:
                snippet = data['featured_snippet'].get('snippet', '')
                if snippet and self.is_content_safe(snippet):
                    all_content.extend(self.extract_quality_content(snippet, query, 2))

            # Priority 4: Organic results from all websites
            if 'organic_results' in data:
                for result in data['organic_results'][:6]:
                    snippet = result.get('snippet', '')
                    if snippet and self.is_content_safe(snippet):
                        all_content.extend(self.extract_quality_content(snippet, query, 1))

            formatted_answer = self.format_medium_answer(all_content[:3], query)
            return formatted_answer if formatted_answer else "No comprehensive information found."

        except Exception as e:
            return "Comprehensive search temporarily unavailable."

    def agent2_serpapi_news_current(self, query):
        """Agent 2: Current News and Recent Information"""
        try:
            # Add recent/news keywords to get current information
            news_query = f"{query} news recent 2024 2025"
            
            params = {
                'api_key': self.config.SERPAI_API_KEY,
                'q': news_query,
                'engine': 'google',
                'num': 6
            }
            response = requests.get('https://serpapi.com/search.json', params=params, timeout=15)
            data = response.json()

            news_content = []

            if 'organic_results' in data:
                for result in data['organic_results']:
                    snippet = result.get('snippet', '')
                    if snippet and self.is_content_safe(snippet):
                        news_content.extend(self.extract_quality_content(snippet, query, 1))

            formatted_answer = self.format_medium_answer(news_content[:3], query)
            return formatted_answer if formatted_answer else "No current information found."

        except Exception as e:
            return "News search temporarily unavailable."

    def agent3_tavily_comprehensive(self, query):
        """Agent 3: Tavily Comprehensive Web Search"""
        try:
            payload = {
                "api_key": self.config.TAVILY_API_KEY,
                "query": query,
                "search_depth": "advanced",
                "include_answer": True,
                "max_results": 8,
                "include_images": False
            }
            response = requests.post('https://api.tavily.com/search', json=payload, timeout=15)
            data = response.json()

            comprehensive_content = []

            # Direct answer from Tavily
            if 'answer' in data and data['answer'] and self.is_content_safe(data['answer']):
                comprehensive_content.extend(self.extract_quality_content(data['answer'], query, 2))

            # Search results from various websites
            if 'results' in data and data['results']:
                for result in data['results'][:5]:
                    content = result.get('content', '')
                    if content and self.is_content_safe(content):
                        comprehensive_content.extend(self.extract_quality_content(content, query, 1))

            formatted_answer = self.format_medium_answer(comprehensive_content[:3], query)
            return formatted_answer if formatted_answer else "No comprehensive information found."

        except Exception as e:
            return "Comprehensive search temporarily unavailable."

    def agent4_tavily_general_web(self, query):
        """Agent 4: General Web Sources via Tavily"""
        try:
            payload = {
                "api_key": self.config.TAVILY_API_KEY,
                "query": query,
                "search_depth": "basic",
                "include_answer": True,
                "max_results": 6
            }
            response = requests.post('https://api.tavily.com/search', json=payload, timeout=15)
            data = response.json()

            general_content = []

            if 'answer' in data and data['answer'] and self.is_content_safe(data['answer']):
                general_content.extend(self.extract_quality_content(data['answer'], query, 2))

            if 'results' in data and data['results']:
                for result in data['results']:
                    content = result.get('content', '')
                    if content and self.is_content_safe(content):
                        general_content.extend(self.extract_quality_content(content, query, 1))

            formatted_answer = self.format_medium_answer(general_content[:3], query)
            return formatted_answer if formatted_answer else "No general web information found."

        except Exception as e:
            return "General web search temporarily unavailable."

    def agent5_serpapi_enhanced(self, query):
        """Agent 5: Enhanced Query Search"""
        try:
            # Create enhanced query for better results
            enhanced_query = f"what is {query} information facts" if not any(word in query.lower() for word in ['what', 'how', 'why', 'when', 'where']) else f"{query} comprehensive information"

            params = {
                'api_key': self.config.SERPAI_API_KEY,
                'q': enhanced_query,
                'engine': 'google',
                'num': 6
            }
            response = requests.get('https://serpapi.com/search.json', params=params, timeout=15)
            data = response.json()

            enhanced_content = []

            # Collect from all available sources
            if 'answer_box' in data:
                ab = data['answer_box']
                if 'answer' in ab and self.is_content_safe(ab['answer']):
                    enhanced_content.extend(self.extract_quality_content(ab['answer'], query, 2))

            if 'knowledge_graph' in data:
                kg_desc = data['knowledge_graph'].get('description', '')
                if kg_desc and self.is_content_safe(kg_desc):
                    enhanced_content.extend(self.extract_quality_content(kg_desc, query, 2))

            if 'organic_results' in data:
                for result in data['organic_results'][:4]:
                    snippet = result.get('snippet', '')
                    if snippet and self.is_content_safe(snippet):
                        enhanced_content.extend(self.extract_quality_content(snippet, query, 1))

            formatted_answer = self.format_medium_answer(enhanced_content[:3], query)
            return formatted_answer if formatted_answer else "No enhanced information found."

        except Exception as e:
            return "Enhanced search temporarily unavailable."

    def evaluate_answer_quality(self, answer, query):
        """Comprehensive answer quality evaluation"""
        if not answer or len(answer) < 30:
            return 0

        if not self.is_content_safe(answer):
            return 0

        score = 60  # Base score for safe content

        # Query relevance
        query_words = set(query.lower().split())
        answer_words = set(answer.lower().split())
        relevance_ratio = len(query_words.intersection(answer_words)) / len(query_words) if query_words else 0
        score += int(relevance_ratio * 25)

        # Medium length preference (ideal for readability)
        length = len(answer)
        if 120 <= length <= 300:  # Perfect medium length
            score += 20
        elif 80 <= length < 120:
            score += 15
        elif 300 <= length <= 400:
            score += 10
        elif length < 60:
            score -= 15

        # Sentence structure (2-4 sentences ideal)
        sentence_count = answer.count('.')
        if 2 <= sentence_count <= 4:
            score += 15
        elif sentence_count == 1:
            score += 5

        # Quality indicators
        if any(pattern in answer.lower() for pattern in [' is ', ' are ', ' was ', ' were ']):
            score += 8

        # Completeness and formatting
        if answer.endswith('.'):
            score += 5

        # Specificity (numbers, proper nouns)
        if re.search(r'\d+', answer):
            score += 8
        if re.search(r'[A-Z][a-z]+', answer):
            score += 6

        # Penalize vague language
        if any(word in answer.lower() for word in ['might', 'could', 'possibly']):
            score -= 5

        return max(0, min(score, 100))

    def get_all_responses_parallel(self, query):
        """Execute all agents in parallel for maximum speed"""
        agents = [
            ("Comprehensive Web Search", self.agent1_serpapi_comprehensive),
            ("Current News & Information", self.agent2_serpapi_news_current),
            ("Tavily Comprehensive", self.agent3_tavily_comprehensive),
            ("General Web Sources", self.agent4_tavily_general_web),
            ("Enhanced Search", self.agent5_serpapi_enhanced)
        ]

        responses = []
        start_time = time.time()

        with ThreadPoolExecutor(max_workers=5) as executor:
            future_to_agent = {executor.submit(agent_func, query): (i+1, name) for i, (name, agent_func) in enumerate(agents)}

            for future in as_completed(future_to_agent):
                agent_id, agent_name = future_to_agent[future]
                try:
                    answer = future.result()
                    quality = self.evaluate_answer_quality(answer, query)

                    responses.append({
                        'agent_id': agent_id,
                        'agent_name': agent_name,
                        'response': answer,
                        'quality_score': quality
                    })

                    print(f"✅ Agent {agent_id} ({agent_name}): Quality {quality}")

                except Exception as e:
                    print(f"❌ Agent {agent_id} ({agent_name}) failed: {str(e)}")
                    responses.append({
                        'agent_id': agent_id,
                        'agent_name': agent_name,
                        'response': "Agent temporarily unavailable.",
                        'quality_score': 0
                    })

        end_time = time.time()
        print(f"⚡ All agents completed in {end_time - start_time:.2f} seconds")

        responses.sort(key=lambda x: x['agent_id'])
        return responses

    def conduct_intelligent_voting(self, responses):
        """Smart voting system to select best answer"""
        # Only high-quality responses can vote
        voting_agents = [r for r in responses if r['quality_score'] > 35]

        if not voting_agents:
            voting_agents = [r for r in responses if r['quality_score'] > 20]

        if not voting_agents:
            return {}

        votes = {}
        for voter in voting_agents:
            candidates = [r for r in responses if r['agent_id'] != voter['agent_id'] and r['quality_score'] > 15]

            if candidates:
                best_candidate = max(candidates, key=lambda x: x['quality_score'])
                vote_target = best_candidate['agent_id']
                vote_weight = voter['quality_score'] / 100
                votes[vote_target] = votes.get(vote_target, 0) + vote_weight

        return votes

    def get_best_response(self, query):
        """Main function: comprehensive web search with safe, medium-length answers"""
        print(f"\n🌐 Processing Web Search Query: {query}")
        print("🚀 Launching all web agents in parallel...")

        responses = self.get_all_responses_parallel(query)
        votes = self.conduct_intelligent_voting(responses)

        # Find the best response
        winner = None
        
        if votes:
            winner_id = max(votes.keys(), key=lambda k: votes[k])
            winner = next(r for r in responses if r['agent_id'] == winner_id)
        else:
            # Fallback: highest quality response
            valid_responses = [r for r in responses if r['quality_score'] > 15 and 
                             r['response'] and len(r['response']) > 40 and 
                             'unavailable' not in r['response']]
            if valid_responses:
                winner = max(valid_responses, key=lambda x: x['quality_score'])

        # Final fallback: any decent response
        if not winner:
            for resp in responses:
                if (resp['response'] and len(resp['response']) > 30 and 
                    'unavailable' not in resp['response'] and 'temporarily' not in resp['response']):
                    winner = resp
                    break

        if winner and winner['response'] and len(winner['response']) > 30:
            print(f"🏆 Winner: {winner['agent_name']} (Quality: {winner['quality_score']})")
            return {
                'best_response': winner['response'],
                'winner_agent': winner['agent_name'],
                'quality_score': winner['quality_score'],
                'vote_summary': f"{winner['agent_name']} selected (Quality: {winner['quality_score']})"
            }
        else:
            return {
                'best_response': "I apologize, but I couldn't find suitable information for your question at this time. Please try rephrasing your question or be more specific about what you're looking for.",
                'winner_agent': 'Fallback Response',
                'quality_score': 0,
                'vote_summary': 'No suitable web answer found'
            }
