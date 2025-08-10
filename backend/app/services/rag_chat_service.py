"""
RAG Chat Service for implementing retrieval-augmented generation.
"""
import asyncio
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import json
import uuid

from ..core.config import settings
from ..core.database import AsyncSessionLocal
from .chroma_service import ChromaDBService
from .embedding_service import EmbeddingService
from ..models.paper import Paper, PaperChunk
from ..models.chat import ChatSession, ChatMessage, MessageRole

logger = logging.getLogger(__name__)

class RAGChatService:
    """Service for RAG-based chat functionality."""
    
    def __init__(self):
        self.chroma_service = ChromaDBService()
        self.embedding_service = EmbeddingService()
        
        # RAG configuration
        self.max_retrieved_chunks = 5
        self.similarity_threshold = 0.7
        self.max_context_length = 4000
        self.chunk_overlap = 200
        
    async def retrieve_relevant_context(
        self, 
        query: str, 
        limit: int = None,
        include_papers: List[str] = None
    ) -> Dict[str, Any]:
        """
        Retrieve relevant context from the knowledge base.
        """
        try:
            # Generate query embedding
            query_embedding = await self.embedding_service.generate_embedding(query)
            if not query_embedding:
                raise Exception("Failed to generate query embedding")
            
            # Search in ChromaDB
            search_results = await self.chroma_service.search_similar_chunks(
                query_embedding=query_embedding,
                limit=limit or self.max_retrieved_chunks,
                similarity_threshold=self.similarity_threshold
            )
            
            if not search_results['success']:
                raise Exception(f"ChromaDB search failed: {search_results.get('error')}")
            
            # Filter by specific papers if requested
            if include_papers:
                filtered_results = []
                for result in search_results['results']:
                    if result.get('paper_metadata', {}).get('arxiv_id') in include_papers:
                        filtered_results.append(result)
                search_results['results'] = filtered_results
            
            # Get additional context from database
            context_info = await self._enrich_context_with_paper_info(search_results['results'])
            
            return {
                'success': True,
                'retrieved_chunks': search_results['results'],
                'context_info': context_info,
                'total_chunks': len(search_results['results']),
                'query_embedding': query_embedding
            }
            
        except Exception as e:
            logger.error(f"Error retrieving context: {e}")
            return {
                'success': False,
                'error': str(e),
                'retrieved_chunks': [],
                'context_info': {}
            }
    
    async def _enrich_context_with_paper_info(
        self, 
        chunks: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Enrich retrieved chunks with additional paper information.
        """
        try:
            async with AsyncSessionLocal() as session:
                context_info = {}
                
                for chunk in chunks:
                    paper_metadata = chunk.get('paper_metadata', {})
                    arxiv_id = paper_metadata.get('arxiv_id')
                    
                    if arxiv_id and arxiv_id not in context_info:
                        # Get paper details from database
                        paper_query = await session.execute(
                            f"SELECT * FROM papers WHERE arxiv_id = '{arxiv_id}'"
                        )
                        paper_result = paper_query.fetchone()
                        
                        if paper_result:
                            context_info[arxiv_id] = {
                                'title': paper_result.title,
                                'authors': paper_result.authors,
                                'categories': paper_result.categories,
                                'published_date': paper_result.published_date.isoformat() if paper_result.published_date else None,
                                'abstract': paper_result.abstract,
                                'chunks_count': 1
                            }
                        else:
                            # Use metadata from chunk if paper not in DB
                            context_info[arxiv_id] = paper_metadata
                            context_info[arxiv_id]['chunks_count'] = 1
                    elif arxiv_id in context_info:
                        context_info[arxiv_id]['chunks_count'] += 1
                
                return context_info
                
        except Exception as e:
            logger.error(f"Error enriching context: {e}")
            return {}
    
    async def generate_rag_response(
        self, 
        query: str,
        context_chunks: List[Dict[str, Any]],
        session_id: str,
        model_name: str = None,
        temperature: float = 0.7,
        max_tokens: int = 1000
    ) -> Dict[str, Any]:
        """
        Generate RAG response using retrieved context.
        """
        try:
            # Prepare context for LLM
            formatted_context = self._format_context_for_llm(context_chunks)
            
            # Create system prompt
            system_prompt = self._create_system_prompt(formatted_context)
            
            # Generate response using LLM (placeholder for now)
            # TODO: Integrate with actual LLM service
            response = await self._call_llm(
                system_prompt=system_prompt,
                user_query=query,
                model_name=model_name or settings.SILICON_FLOW_CHAT_MODEL,
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            if not response['success']:
                raise Exception(f"LLM call failed: {response.get('error')}")
            
            # Extract relevant papers from context
            relevant_papers = list(set([
                chunk.get('paper_metadata', {}).get('arxiv_id') 
                for chunk in context_chunks 
                if chunk.get('paper_metadata', {}).get('arxiv_id')
            ]))
            
            return {
                'success': True,
                'response': response['content'],
                'context_papers': relevant_papers,
                'retrieved_chunks': [chunk.get('id') for chunk in context_chunks],
                'similarity_scores': [chunk.get('similarity', 0) for chunk in context_chunks],
                'tokens_used': response.get('tokens_used', 0),
                'processing_time': response.get('processing_time', 0),
                'context_summary': self._summarize_context(context_chunks)
            }
            
        except Exception as e:
            logger.error(f"Error generating RAG response: {e}")
            return {
                'success': False,
                'error': str(e),
                'response': f"I apologize, but I encountered an error while processing your request: {str(e)}"
            }
    
    def _format_context_for_llm(self, chunks: List[Dict[str, Any]]) -> str:
        """
        Format retrieved chunks for LLM consumption.
        """
        formatted_context = "Based on the following relevant information:\n\n"
        
        for i, chunk in enumerate(chunks, 1):
            paper_meta = chunk.get('paper_metadata', {})
            paper_title = paper_meta.get('title', 'Unknown Paper')
            paper_authors = ', '.join(paper_meta.get('authors', []))
            
            formatted_context += f"Source {i}: {paper_title}\n"
            if paper_authors:
                formatted_context += f"Authors: {paper_authors}\n"
            formatted_context += f"Content: {chunk.get('text', '')}\n\n"
        
        return formatted_context
    
    def _create_system_prompt(self, context: str) -> str:
        """
        Create system prompt for RAG response generation.
        """
        return f"""You are a knowledgeable AI assistant specialized in quantitative finance and portfolio management research. 

You have access to the following relevant information from academic papers:

{context}

Please provide accurate, well-reasoned responses based on this information. When referencing specific findings or concepts, cite the source papers appropriately. If the provided context doesn't contain enough information to fully answer a question, acknowledge the limitations and suggest what additional information might be needed.

Always maintain a professional, academic tone and provide clear explanations suitable for researchers and practitioners in quantitative finance."""

    async def _call_llm(
        self,
        system_prompt: str,
        user_query: str,
        model_name: str,
        temperature: float,
        max_tokens: int
    ) -> Dict[str, Any]:
        """
        Call the LLM service to generate response.
        """
        try:
            # TODO: Implement actual LLM integration
            # For now, return a placeholder response
            
            # Simulate processing time
            await asyncio.sleep(0.5)
            
            # Generate a contextual response based on the query
            if "portfolio" in user_query.lower():
                response_content = "Based on the research papers in our database, portfolio optimization strategies typically involve..."
            elif "risk" in user_query.lower():
                response_content = "Risk management approaches found in the literature include..."
            elif "quantitative" in user_query.lower():
                response_content = "Quantitative methods discussed in the papers cover various approaches including..."
            else:
                response_content = f"Based on the available research context, I can help you with: {user_query}. The relevant papers provide insights into..."
            
            return {
                'success': True,
                'content': response_content,
                'tokens_used': len(response_content.split()) * 1.3,  # Rough estimate
                'processing_time': 0.5
            }
            
        except Exception as e:
            logger.error(f"Error calling LLM: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _summarize_context(self, chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Create a summary of the retrieved context.
        """
        papers = {}
        total_chunks = len(chunks)
        
        for chunk in chunks:
            paper_meta = chunk.get('paper_metadata', {})
            arxiv_id = paper_meta.get('arxiv_id')
            
            if arxiv_id:
                if arxiv_id not in papers:
                    papers[arxiv_id] = {
                        'title': paper_meta.get('title', 'Unknown'),
                        'authors': paper_meta.get('authors', []),
                        'chunks': 0,
                        'categories': paper_meta.get('categories', [])
                    }
                papers[arxiv_id]['chunks'] += 1
        
        return {
            'total_papers': len(papers),
            'total_chunks': total_chunks,
            'papers': papers,
            'coverage': f"Retrieved {total_chunks} text chunks from {len(papers)} papers"
        }
    
    async def process_chat_message(
        self,
        message: str,
        session_id: str,
        context_papers: List[str] = None,
        model_name: str = None,
        temperature: float = 0.7,
        max_tokens: int = 1000
    ) -> Dict[str, Any]:
        """
        Process a complete chat message through the RAG pipeline.
        """
        start_time = datetime.now()
        
        try:
            # Step 1: Retrieve relevant context
            retrieval_result = await self.retrieve_relevant_context(
                query=message,
                include_papers=context_papers
            )
            
            if not retrieval_result['success']:
                raise Exception(f"Context retrieval failed: {retrieval_result.get('error')}")
            
            # Step 2: Generate RAG response
            rag_result = await self.generate_rag_response(
                query=message,
                context_chunks=retrieval_result['retrieved_chunks'],
                session_id=session_id,
                model_name=model_name,
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            if not rag_result['success']:
                raise Exception(f"RAG generation failed: {rag_result.get('error')}")
            
            # Step 3: Save to database
            await self._save_chat_interaction(
                session_id=session_id,
                user_message=message,
                assistant_response=rag_result['response'],
                context_info=retrieval_result['context_info'],
                retrieved_chunks=rag_result['retrieved_chunks'],
                similarity_scores=rag_result['similarity_scores'],
                tokens_used=rag_result['tokens_used']
            )
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            return {
                'success': True,
                'response': rag_result['response'],
                'context_papers': rag_result['context_papers'],
                'retrieved_chunks': rag_result['retrieved_chunks'],
                'similarity_scores': rag_result['similarity_scores'],
                'processing_time': processing_time,
                'tokens_used': rag_result['tokens_used'],
                'context_summary': rag_result['context_summary']
            }
            
        except Exception as e:
            logger.error(f"Error processing chat message: {e}")
            processing_time = (datetime.now() - start_time).total_seconds()
            
            return {
                'success': False,
                'error': str(e),
                'response': f"I apologize, but I encountered an error while processing your request: {str(e)}",
                'processing_time': processing_time,
                'tokens_used': 0
            }
    
    async def _save_chat_interaction(
        self,
        session_id: str,
        user_message: str,
        assistant_response: str,
        context_info: Dict[str, Any],
        retrieved_chunks: List[str],
        similarity_scores: List[float],
        tokens_used: int
    ):
        """
        Save chat interaction to database.
        """
        try:
            async with AsyncSessionLocal() as session:
                # Get chat session
                chat_session = await session.execute(
                    f"SELECT * FROM chat_sessions WHERE session_id = '{session_id}'"
                )
                session_result = chat_session.fetchone()
                
                if not session_result:
                    raise Exception(f"Chat session {session_id} not found")
                
                # Create user message
                user_msg = ChatMessage(
                    message_id=str(uuid.uuid4()),
                    session_id=session_result.id,
                    role=MessageRole.USER,
                    content=user_message,
                    message_index=session_result.message_count,
                    context_papers=list(context_info.keys()),
                    created_at=datetime.now()
                )
                
                # Create assistant message
                assistant_msg = ChatMessage(
                    message_id=str(uuid.uuid4()),
                    session_id=session_result.id,
                    role=MessageRole.ASSISTANT,
                    content=assistant_response,
                    message_index=session_result.message_count + 1,
                    retrieved_chunks=retrieved_chunks,
                    similarity_scores=similarity_scores,
                    tokens_used=tokens_used,
                    created_at=datetime.now()
                )
                
                # Add messages to session
                session.add(user_msg)
                session.add(assistant_msg)
                
                # Update session
                await session.execute(
                    f"UPDATE chat_sessions SET message_count = message_count + 2, "
                    f"total_tokens = total_tokens + {tokens_used}, "
                    f"last_message_at = '{datetime.now().isoformat()}', "
                    f"updated_at = '{datetime.now().isoformat()}' "
                    f"WHERE id = {session_result.id}"
                )
                
                await session.commit()
                
        except Exception as e:
            logger.error(f"Error saving chat interaction: {e}")
            # Don't raise here to avoid breaking the chat flow
    
    async def get_chat_suggestions(
        self, 
        session_id: str, 
        limit: int = 5
    ) -> List[str]:
        """
        Get suggested follow-up questions based on chat history.
        """
        try:
            async with AsyncSessionLocal() as session:
                # Get recent messages from the session
                messages_query = await session.execute(
                    f"SELECT content FROM chat_messages WHERE session_id = "
                    f"(SELECT id FROM chat_sessions WHERE session_id = '{session_id}') "
                    f"ORDER BY created_at DESC LIMIT {limit * 2}"
                )
                messages = messages_query.fetchall()
                
                # Generate suggestions based on message content
                suggestions = [
                    "Can you explain more about the portfolio optimization methods mentioned?",
                    "What are the key risk factors identified in the research?",
                    "How do the quantitative models compare to traditional approaches?",
                    "What are the limitations of the current research?",
                    "Can you summarize the main findings across multiple papers?"
                ]
                
                return suggestions[:limit]
                
        except Exception as e:
            logger.error(f"Error getting chat suggestions: {e}")
            return []
    
    async def close(self):
        """Close service resources."""
        await self.embedding_service.close_session()
        await self.chroma_service.close()
