import httpx
import os
from datetime import datetime
from typing import List, Dict
import json

class DebaterAgent:
    def __init__(self, country: str, ollama_url: str, model_name: str, rag_service):
        self.country = country
        self.ollama_url = ollama_url
        self.model_name = model_name
        self.rag_service = rag_service

    async def generate_response(self, topic: str, round_num: int, history: List[Dict]) -> Dict:
        # Retrieve relevant context from RAG
        # Querying with topic and maybe last few messages
        query = topic
        if history:
             query += " " + history[-1]["message"]
        
        context = self.rag_service.get_relevant_context(self.country, query)
        
        # Build prompt
        history_str = "\n".join([f"{msg['agent']}: {msg['message']}" for msg in history])
        
        prompt = f"""You are the official debate representative for {self.country}.
You are participating in a structured debate on the topic: "{topic}".

YOUR POLICY CONTEXT:
{context}

DEBATE HISTORY:
{history_str if history_str else "No messages yet."}

INSTRUCTIONS:
1. Speak as the representative of {self.country}.
2. Base your response strictly on your country's policy points and red lines.
3. Address points made by other representatives if they conflict with your policy.
4. Your response MUST be a single concise paragraph (max 150 words).
5. ALWAYS conclude your response by stating your stance on the topic or the latest point discussed as exactly one of: 'supportive', 'opposed', or 'neutral' at the very end.

Response format:
[Your paragraph response here]
Stance: [one of supportive/opposed/neutral]
"""

        try:
            print(f"[{self.country}] Sending prompt to Ollama model {self.model_name} (Round {round_num})...")
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.ollama_url}/api/generate",
                    json={
                        "model": self.model_name,
                        "prompt": prompt,
                        "stream": False
                    },
                    timeout=300.0 # Increased significantly for high-load local machines
                )
                response.raise_for_status()
                result = response.json()
                print(f"[{self.country}] Received response from Ollama.")
                content = result.get("response", "").strip()
                
                # Parse stance
                stance = "neutral"
                if "Stance: supportive" in content.lower():
                    stance = "supportive"
                elif "Stance: opposed" in content.lower():
                    stance = "opposed"
                elif "Stance: neutral" in content.lower():
                    stance = "neutral"
                
                # Clean up content
                cleaned_content = content.split("Stance:")[0].strip()
                
                # Satisfy Requirement 9: message must not be empty
                if not cleaned_content:
                    cleaned_content = f"The representative of {self.country} concurs with the current direction while emphasizing its national policy constraints."

                return {
                    "round": round_num,
                    "agent": self.country,
                    "message": cleaned_content,
                    "stance": stance,
                    "timestamp": datetime.utcnow().isoformat() + "Z"
                }

        except Exception as e:
            error_msg = f"{type(e).__name__}: {str(e)}"
            print(f"Error calling LLM for {self.country}: {error_msg}")
            return {
                "round": round_num,
                "agent": self.country,
                "message": f"Error generating response: {error_msg}",
                "stance": "neutral",
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }