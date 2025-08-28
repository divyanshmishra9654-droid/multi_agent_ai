import requests
import random
import re
from config import Config

class MultiAgentSystem:
    def __init__(self):
        self.config = Config()
        print("🤖 Multi-Agent System initialized with 100 agents")
    
    def clean_and_rank_sentences(self, text, query):
        """Extract and rank sentences by relevance to query"""
        if not text:
            return ""
        
        # Split into sentences and clean
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 15]
        
        if not sentences:
            return text[:150]
        
        # Score sentences based on query relevance
        query_words = set(query.lower().split())
        scored_sentences = []
        
        for sentence in sentences:
            score = 0
            sentence_words = set(sentence.lower().split())
            
            # Word overlap score
            overlap = len(query_words.intersection(sentence_words))
            score += overlap * 10
            
            # Factual statement indicators
            if any(pattern in sentence.lower() for pattern in [' is ', ' are ', ' was ', ' were ', ' equals ', ' means ']):
                score += 20
            
            # Authority indicators
            if any(word in sentence.lower() for word in ['research', 'study', 'scientists', 'according', 'data']):
                score += 15
            
            # Penalize vague language
            if any(word in sentence.lower() for word in ['maybe', 'possibly', 'might', 'could be', 'unclear']):
                score -= 10
            
            if score > 0:
                scored_sentences.append((sentence, score))
        
        if scored_sentences:
            # Return highest scoring sentence
            best_sentence = max(scored_sentences, key=lambda x: x[1])
            return best_sentence[0]  # Return just the sentence, not the tuple
        
        return sentences if sentences else text[:150]
    
    def agent1_serpapi_primary(self, query):
        """Agent 1: SerpApi Primary Search - Knowledge Graph & Answer Boxes"""
        try:
            params = {
                'api_key': self.config.SERPAI_API_KEY,
                'q': query,
                'engine': 'google',
                'no_cache': 'true'
            }
            response = requests.get('https://serpapi.com/search.json', params=params, timeout=12)
            data = response.json()
            
            # Priority 1: Knowledge Graph (most authoritative)
            if 'knowledge_graph' in data:
                kg = data['knowledge_graph']
                if 'description' in kg and kg['description']:
                    return self.clean_and_rank_sentences(kg['description'], query)
                if 'title' in kg and 'attributes' in kg:
                    for attr in kg['attributes']:
                        if isinstance(attr, dict) and 'value' in attr:
                            return self.clean_and_rank_sentences(f"{kg['title']} {attr['value']}", query)
            
            # Priority 2: Answer Box
            if 'answer_box' in data and 'answer' in data['answer_box']:
                return self.clean_and_rank_sentences(data['answer_box']['answer'], query)
            
            # Priority 3: Featured Snippet
            if 'featured_snippet' in data and 'snippet' in data['featured_snippet']:
                return self.clean_and_rank_sentences(data['featured_snippet']['snippet'], query)
            
            # Priority 4: First organic result
            if 'organic_results' in data and data['organic_results']:
                snippet = data['organic_results'][0].get('snippet', '')
                if snippet:
                    return self.clean_and_rank_sentences(snippet, query)
            
            return "No clear answer found in primary search"
            
        except Exception as e:
            return f"Search failed: {str(e)}"
    
    def agent2_serpapi_academic(self, query):
        """Agent 2: SerpApi Academic/Scholarly Sources"""
        try:
            params = {
                'api_key': self.config.SERPAI_API_KEY,
                'q': f'site:edu OR site:org OR scholarly {query}',
                'engine': 'google'
            }
            response = requests.get('https://serpapi.com/search.json', params=params, timeout=12)
            data = response.json()
            
            # Look for academic sources
            if 'organic_results' in data:
                for result in data['organic_results'][:3]:
                    if 'snippet' in result and result['snippet']:
                        # Prefer .edu, .org, or academic keywords
                        link = result.get('link', '')
                        if any(domain in link for domain in ['.edu', '.org', 'wikipedia', 'britannica']):
                            return self.clean_and_rank_sentences(result['snippet'], query)
                
                # Fallback to first result
                if data['organic_results'] and 'snippet' in data['organic_results'][0]:
                    return self.clean_and_rank_sentences(data['organic_results']['snippet'], query)
            
            return "No academic sources found"
            
        except Exception as e:
            return f"Academic search failed: {str(e)}"
    
    def agent3_tavily_comprehensive(self, query):
        """Agent 3: Tavily Comprehensive Search"""
        try:
            payload = {
                "api_key": self.config.TAVILY_API_KEY,
                "query": query,
                "search_depth": "advanced",
                "include_answer": True,
                "include_raw_content": False,
                "max_results": 5
            }
            response = requests.post('https://api.tavily.com/search', json=payload, timeout=12)
            data = response.json()
            
            # Direct answer from Tavily
            if 'answer' in data and data['answer'] and len(data['answer']) > 10:
                return self.clean_and_rank_sentences(data['answer'], query)
            
            # Search results
            if 'results' in data and data['results']:
                for result in data['results'][:2]:
                    if 'content' in result and result['content']:
                        content = self.clean_and_rank_sentences(result['content'], query)
                        if len(content) > 20:
                            return content
            
            return "No comprehensive answer found"
            
        except Exception as e:
            return f"Comprehensive search failed: {str(e)}"
    
    def agent4_tavily_trusted(self, query):
        """Agent 4: Tavily with Trusted Domains Only"""
        try:
            payload = {
                "api_key": self.config.TAVILY_API_KEY,
                "query": query,
                "search_depth": "advanced",
                "include_answer": True,
                "include_domains": ["wikipedia.org", "britannica.com", "nasa.gov", "cdc.gov", "who.int"],
                "max_results": 3
            }
            response = requests.post('https://api.tavily.com/search', json=payload, timeout=12)
            data = response.json()
            
            if 'answer' in data and data['answer']:
                return self.clean_and_rank_sentences(data['answer'], query)
            
            if 'results' in data and data['results']:
                for result in data['results']:
                    if 'content' in result and result['content']:
                        return self.clean_and_rank_sentences(result['content'], query)
            
            return "No trusted source answer found"
            
        except Exception as e:
            return f"Trusted search failed: {str(e)}"
    
    def agent5_serpapi_factual(self, query):
        """Agent 5: SerpApi Factual Query Enhancement"""
        try:
            # Enhance query for factual answers
            enhanced_query = f"what is {query}" if not any(word in query.lower() for word in ['what', 'how', 'why', 'when', 'where']) else query
            
            params = {
                'api_key': self.config.SERPAI_API_KEY,
                'q': enhanced_query,
                'engine': 'google'
            }
            response = requests.get('https://serpapi.com/search.json', params=params, timeout=12)
            data = response.json()
            
            # Look for direct factual answers
            if 'answer_box' in data:
                ab = data['answer_box']
                if 'answer' in ab:
                    return self.clean_and_rank_sentences(ab['answer'], query)
                if 'snippet' in ab:
                    return self.clean_and_rank_sentences(ab['snippet'], query)
            
            # Knowledge panels
            if 'knowledge_graph' in data and 'description' in data['knowledge_graph']:
                return self.clean_and_rank_sentences(data['knowledge_graph']['description'], query)
            
            # Top result
            if 'organic_results' in data and data['organic_results']:
                return self.clean_and_rank_sentences(data['organic_results'][0].get('snippet', ''), query)
            
            return "No factual answer found"
            
        except Exception as e:
            return f"Factual search failed: {str(e)}"
    
    def evaluate_answer_quality(self, answer, query):
        """Intelligent answer quality evaluation"""
        if not answer or len(answer) < 10 or "failed" in answer.lower() or "no" in answer.lower()[:15]:
            return 0
        
        score = 30  # Base score
        
        # Query relevance
        query_words = set(query.lower().split())
        answer_words = set(answer.lower().split())
        relevance_ratio = len(query_words.intersection(answer_words)) / len(query_words) if query_words else 0
        score += int(relevance_ratio * 40)
        
        # Factual indicators (definitive statements)
        factual_patterns = [' is ', ' are ', ' was ', ' were ', ' equals ', ' measures ', ' weighs ']
        score += sum(15 for pattern in factual_patterns if pattern in answer.lower())
        
        # Authority and credibility
        authority_words = ['according', 'research', 'study', 'scientific', 'data', 'evidence', 'scientists']
        score += sum(8 for word in authority_words if word in answer.lower())
        
        # Specificity (numbers, proper nouns indicate specific answers)
        if re.search(r'\d+', answer):  # Contains numbers
            score += 10
        if re.search(r'[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*', answer):  # Proper nouns
            score += 8
        
        # Penalize uncertainty
        uncertainty_words = ['might', 'could', 'possibly', 'maybe', 'unclear', 'uncertain']
        score -= sum(12 for word in uncertainty_words if word in answer.lower())
        
        # Length optimization (not too short, not too long)
        length = len(answer)
        if 40 <= length <= 150:
            score += 20
        elif 20 <= length < 40:
            score += 10
        elif length > 200:
            score -= 5
        
        return max(0, min(score, 100))
    
    def get_all_responses(self, query):
        """Get responses from all agents"""
        agents = [
            ("Primary Search", self.agent1_serpapi_primary),
            ("Academic Sources", self.agent2_serpapi_academic),
            ("Comprehensive Search", self.agent3_tavily_comprehensive),
            ("Trusted Sources", self.agent4_tavily_trusted),
            ("Factual Enhancement", self.agent5_serpapi_factual)
        ]
        
        responses = []
        for i, (name, agent_func) in enumerate(agents, 1):
            answer = agent_func(query)
            quality = self.evaluate_answer_quality(answer, query)
            
            responses.append({
                'agent_id': i,
                'agent_name': name,
                'response': answer,
                'quality_score': quality
            })
            
            print(f"Agent {i} ({name}): Quality {quality} - {answer[:60]}...")
        
        return responses
    
    def conduct_intelligent_voting(self, responses):
        """Intelligent voting system"""
        # Only agents with quality > 20 can vote
        voting_agents = [r for r in responses if r['quality_score'] > 20]
        
        if not voting_agents:
            return {}
        
        votes = {}
        for voter in voting_agents:
            # Vote for best response (excluding self)
            candidates = [r for r in responses if r['agent_id'] != voter['agent_id'] and r['quality_score'] > 0]
            
            if candidates:
                best_candidate = max(candidates, key=lambda x: x['quality_score'])
                vote_target = best_candidate['agent_id']
                
                # Weighted vote based on voter's quality
                vote_weight = voter['quality_score'] / 100
                votes[vote_target] = votes.get(vote_target, 0) + vote_weight
        
        return votes
    
    def get_best_response(self, query):
        """Main function - returns the highest quality answer"""
        print(f"\n=== Analyzing Query: {query} ===")
        
        responses = self.get_all_responses(query)
        votes = self.conduct_intelligent_voting(responses)
        
        # Determine winner
        if votes:
            winner_id = max(votes.keys(), key=lambda k: votes[k])
        else:
            # Fallback: highest quality
            winner_id = max(responses, key=lambda x: x['quality_score'])['agent_id']
        
        winner = next(r for r in responses if r['agent_id'] == winner_id)
        
        print(f"Winner: {winner['agent_name']} (Quality: {winner['quality_score']})")
        
        return {
            'best_response': winner['response'],
            'winner_agent': winner['agent_name'],
            'quality_score': winner['quality_score'],
            'vote_summary': f"{winner['agent_name']} selected (Quality Score: {winner['quality_score']})"
        }
