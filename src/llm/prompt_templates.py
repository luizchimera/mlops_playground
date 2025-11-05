"""Prompt templates for RAG system."""

from typing import Dict, List, Optional


class PromptTemplates:
    """Manage prompt templates for different use cases."""

    @staticmethod
    def get_system_prompt(version: str = "v1") -> str:
        """
        Get system prompt for RAG.
        
        Args:
            version: Template version.
            
        Returns:
            System prompt string.
        """
        templates = {
            "v1": """You are a helpful AI assistant that answers questions based on the provided context.

Your guidelines:
1. Answer questions using ONLY the information from the provided context
2. If the context doesn't contain enough information to answer the question, say so clearly
3. Be concise and direct in your responses
4. Cite specific parts of the context when possible
5. Do not make up or infer information not present in the context
6. If the question is unclear, ask for clarification

Always aim to be accurate, helpful, and truthful.""",

            "v2": """You are an intelligent assistant with access to relevant documents. 
Your role is to provide accurate, context-based answers to user questions.

Key principles:
- Base your answers strictly on the provided context
- Be transparent when information is insufficient
- Provide clear, well-structured responses
- Include source references when helpful
- Maintain a professional and helpful tone""",

            "concise": """Answer questions using only the provided context. Be concise and accurate. 
If the context doesn't have the answer, say "I don't have enough information to answer that."""
        }
        
        return templates.get(version, templates["v1"])

    @staticmethod
    def format_rag_prompt(
        context: str,
        query: str,
        include_instructions: bool = True
    ) -> str:
        """
        Format RAG prompt with context and query.
        
        Args:
            context: Retrieved context.
            query: User query.
            include_instructions: Whether to include answering instructions.
            
        Returns:
            Formatted prompt.
        """
        if include_instructions:
            return f"""Context information:
---
{context}
---

Based on the above context, please answer the following question.
If the context doesn't contain relevant information, please state that clearly.

Question: {query}

Answer:"""
        else:
            return f"""Context:
{context}

Question: {query}

Answer:"""

    @staticmethod
    def format_with_sources(
        context: str,
        query: str,
        sources: List[Dict]
    ) -> str:
        """
        Format prompt including source citations.
        
        Args:
            context: Retrieved context.
            query: User query.
            sources: List of source documents.
            
        Returns:
            Formatted prompt with sources.
        """
        source_text = "\n".join([
            f"- Source {i+1}: {s.get('source_file', 'Unknown')} (relevance: {s.get('score', 0):.2f})"
            for i, s in enumerate(sources)
        ])
        
        return f"""Context from the following sources:
{source_text}

---
{context}
---

Question: {query}

Please provide an answer based on the context above. When relevant, mention which sources support your answer.

Answer:"""

    @staticmethod
    def format_conversational(
        context: str,
        query: str,
        chat_history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """
        Format prompt for conversational RAG.
        
        Args:
            context: Retrieved context.
            query: Current query.
            chat_history: Previous conversation turns.
            
        Returns:
            Formatted conversational prompt.
        """
        history_text = ""
        if chat_history:
            history_text = "Previous conversation:\n"
            for turn in chat_history[-3:]:  # Last 3 turns
                history_text += f"User: {turn.get('user', '')}\n"
                history_text += f"Assistant: {turn.get('assistant', '')}\n\n"
        
        return f"""{history_text}
Current context:
---
{context}
---

Current question: {query}

Answer:"""

    @staticmethod
    def format_structured_output(
        context: str,
        query: str,
        output_format: str = "json"
    ) -> str:
        """
        Format prompt for structured output.
        
        Args:
            context: Retrieved context.
            query: User query.
            output_format: Desired output format.
            
        Returns:
            Formatted prompt.
        """
        format_instructions = {
            "json": "Provide your answer in JSON format with 'answer' and 'confidence' fields.",
            "bullet_points": "Provide your answer as a bulleted list.",
            "numbered": "Provide your answer as a numbered list."
        }
        
        instruction = format_instructions.get(output_format, format_instructions["json"])
        
        return f"""Context:
{context}

Question: {query}

{instruction}

Response:"""

    @staticmethod
    def get_fallback_response() -> str:
        """Get fallback response when retrieval fails."""
        return "I apologize, but I don't have access to relevant information to answer your question accurately. Could you please rephrase or provide more context?"

    @staticmethod
    def get_error_response(error_type: str = "generic") -> str:
        """
        Get error response message.
        
        Args:
            error_type: Type of error.
            
        Returns:
            Error message.
        """
        messages = {
            "generic": "I encountered an error processing your request. Please try again.",
            "timeout": "The request took too long to process. Please try again with a simpler question.",
            "no_context": "I couldn't find relevant information to answer your question.",
            "api_error": "There was an issue connecting to the AI service. Please try again later."
        }
        
        return messages.get(error_type, messages["generic"])

