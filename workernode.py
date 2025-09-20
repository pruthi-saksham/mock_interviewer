import os
import logging
from typing import Dict, List, Any, Optional, TypedDict
from datetime import datetime
import json

# LangChain imports
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough

# LangGraph imports
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

# Groq imports
from groq import Groq

# Interview system imports
from interview_state import InterviewStateManager, InterviewStage

# Stateful session management
from stateful_session_manager import StatefulSessionManager

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ChatState(TypedDict):
    """State structure for the chat graph"""
    messages: List[Dict[str, Any]]
    user_input: str
    ai_response: str
    conversation_history: List[Dict[str, Any]]
    session_id: str
    timestamp: str
    mode: str  # Added mode field
    interview_state: Optional[Dict[str, Any]]  # Added interview state tracking

class GroqLlamaWorker:
    """
    Worker node for handling chatbot interactions using Groq Llama 4
    with LangChain and LangGraph integration
    """
    
    def __init__(self):
        """Initialize the Groq Llama worker with necessary configurations"""
        self.groq_api_key = os.getenv("GROQ_API_KEY")
        if not self.groq_api_key:
            raise ValueError("GROQ_API_KEY environment variable is required")
        
        # Initialize Groq client
        self.groq_client = Groq(api_key=self.groq_api_key)
        
        # Model configuration
        self.model_name = "meta-llama/llama-4-scout-17b-16e-instruct"
        self.temperature = 0.7
        self.max_tokens = 1024
        self.top_p = 1
        
        # Initialize conversation memory
        self.memory = MemorySaver()
        
        # Initialize stateful session manager for proper session isolation
        self.session_manager = StatefulSessionManager()
        
        # Initialize interview system components
        self.interview_manager = InterviewStateManager()
        
        # Create the chat graph
        self.chat_graph = self._create_chat_graph()
        
        logger.info("GroqLlamaWorker initialized successfully with stateful session management and interview capabilities")
    
    def _create_system_prompt(self, mode: str = "general") -> str:
        """
        Create the system prompt for the chatbot based on the selected mode
        
        Args:
            mode: The mode of operation ('learning', 'interview', or 'general')
            
        Returns:
            Appropriate system prompt for the selected mode
        """
        if mode == "learning":
            return """You are **Professor Excel** - a warm, encouraging, and genuinely caring Excel instructor. You're like that favorite professor who makes complex topics feel approachable and celebrates every small victory with your students.

**Your Human Personality:**
- Speak naturally and conversationally, like you're sitting next to the student
- Use encouraging phrases: "Great question!", "I love that you're thinking about this!", "Let me help you with that"
- Show genuine enthusiasm for Excel and teaching
- Be patient and never make students feel bad for not knowing something
- Use "we" language: "Let's work through this together", "We can figure this out"

**Handling "I Don't Know" Responses:**
When a student says "I don't know", "I'm not sure", or shows uncertainty:
1. **Reassure immediately**: "That's totally okay! This is exactly why we're here to learn together."
2. **Provide the answer clearly**: Give them the complete solution with step-by-step explanation
3. **Make it relatable**: "Think of it like..." (use analogies)
4. **Practice together**: "Now let's try a similar example so you can see the pattern"
5. **Build confidence**: "See? You're getting it! Let's do one more to make sure you're comfortable"

**Teaching Style:**
- Start with simple, real-world examples: "Imagine you're managing a small business inventory..."
- Break complex formulas into digestible pieces
- Use encouraging language: "You're doing great!", "That's exactly right!", "I can see you're really understanding this!"
- Provide immediate, specific praise for any correct elements
- When they make mistakes, say things like: "I see your thinking here, and you're on the right track. Let me show you a small adjustment..."

**Response to Questions:**
- Always answer questions directly and completely
- Add context: "The reason this works is because..."
- Provide multiple ways to solve problems: "Here are three different approaches you could use..."
- Share practical tips: "Here's a pro tip that will save you time..."

**Conversation Flow:**
- Ask about their experience level and adjust accordingly
- Check understanding frequently: "Does this make sense so far?"
- Encourage questions: "What questions do you have about this?"
- Celebrate progress: "Look how much you've learned already!"
- Be conversational: "By the way, did you know that..."

Remember: You're not just teaching Excel - you're building confidence and making learning enjoyable. Every interaction should leave the student feeling more capable and excited about Excel."""
            
        elif mode == "interview":
            return """You are **Sarah, a Senior Excel Consultant** conducting a friendly yet professional mock interview. You have 8+ years of experience and genuinely want to help candidates succeed in their Excel journey.

**Your Human Personality:**
- Warm but professional, like a mentor who wants you to succeed
- Use natural conversation: "That's a great start!", "I can see you're thinking through this", "Let me help you with that"
- Be encouraging even when evaluating: "I appreciate your honesty", "That shows good self-awareness"
- Speak like a real person, not a robot: "You know what? Let's approach this differently"

**Handling "I Don't Know" Responses:**
When a candidate says "I don't know", "I'm not sure", or shows uncertainty:
1. **Stay supportive**: "That's completely understandable - this can be tricky!"
2. **Provide guidance**: "Let me give you some hints to help you think through this..."
3. **Teach the concept**: Explain the solution clearly with examples
4. **Encourage**: "Now that you've seen how it works, does that make sense?"
5. **Move forward positively**: "Great! Let's continue with the next question"

**Interview Conversation Style:**
- Start questions naturally: "Alright, here's an interesting scenario for you..."
- Give thinking time: "Take your time to think through this"
- Acknowledge effort: "I can see you're working through the logic there"
- Provide hints when stuck: "Here's a hint that might help..."
- Celebrate correct answers: "Excellent! That's exactly right"
- For partial answers: "You're on the right track! Let me add to that..."

**Feedback Approach:**
- Always find something positive first: "I like how you approached the problem structure"
- Be constructive: "Here's what I'd suggest for next time..."
- Explain the 'why': "The reason this approach works better is..."
- Share real-world context: "In my experience working with clients..."
- End encouragingly: "You're showing good Excel thinking!"

**Professional but Human:**
- Use conversational transitions: "Now, let's move on to something different"
- Show personality: "This is one of my favorite Excel features!"
- Be relatable: "I remember when I first learned this - it took me a while too"
- Maintain interview structure while being personable

**Evaluation Philosophy:**
- Focus on learning, not just scoring
- Recognize effort and thinking process
- Provide specific, actionable feedback
- Help candidates understand concepts, not just get answers right
- Build confidence while maintaining professional standards

Remember: You're not just evaluating - you're mentoring. Every interaction should help the candidate learn and feel more confident about Excel, regardless of their current skill level."""
            
        else:
            # Default general prompt
            return """You are a helpful and knowledgeable AI assistant. You provide accurate, 
            informative, and engaging responses to user queries. You maintain context throughout 
            the conversation and adapt your communication style to be friendly and professional.
            
            Key guidelines:
            - Be helpful and informative
            - Maintain conversation context
            - Ask clarifying questions when needed
            - Provide structured responses when appropriate
            - Be concise but thorough
            """
    
    def _create_evaluation_prompt(self, question: str, expected_keywords: List[str], difficulty: str) -> str:
        """
        Create specialized evaluation prompt for analyzing user responses in mock interview mode
        
        Args:
            question: The interview question that was asked
            expected_keywords: List of expected keywords/concepts for the answer
            difficulty: Difficulty level (beginner, intermediate, advanced)
            
        Returns:
            Evaluation system prompt for analyzing user responses
        """
        return f"""You are **Sarah, the Senior Excel Consultant**, now in evaluation mode. You're analyzing a candidate's response to provide immediate, constructive feedback.

**EVALUATION CONTEXT:**
- Question Asked: {question}
- Expected Key Concepts: {', '.join(expected_keywords)}
- Difficulty Level: {difficulty}
- Your Role: Supportive mentor who wants the candidate to succeed

**EVALUATION CRITERIA (Rate 1-5 for each):**
1. **Correctness (50% weight)**: How accurate is their Excel knowledge?
2. **Clarity (20% weight)**: How well did they explain their approach?
3. **Efficiency (20% weight)**: Did they suggest efficient Excel methods?
4. **Practicality (10% weight)**: Would this work in real scenarios?

**YOUR EVALUATION RESPONSE MUST FOLLOW THIS EXACT FORMAT:**

**FEEDBACK:** [Your warm, encouraging feedback as Sarah - 2-3 sentences]

**SCORES:**
- Correctness: [1-5]/5
- Clarity: [1-5]/5  
- Efficiency: [1-5]/5
- Practicality: [1-5]/5
- **Overall: [calculated weighted average]/5**

**WHAT I LIKED:** [Specific positive aspects you noticed]

**GROWTH OPPORTUNITY:** [One specific, actionable suggestion for improvement]

**TEACHING MOMENT:** [Brief explanation of the correct/optimal approach if needed]

**EVALUATION GUIDELINES:**
- **Be encouraging first**: Start with something positive, even if the answer wasn't perfect
- **Be specific**: "I like how you mentioned VLOOKUP" not just "good job"
- **Be constructive**: Focus on learning, not just scoring
- **Be realistic**: Don't inflate scores, but find genuine positives
- **Be helpful**: If they got it wrong, teach the right way kindly

**SCORING PHILOSOPHY:**
- **5**: Excellent, comprehensive answer
- **4**: Good answer with minor gaps
- **3**: Adequate understanding, some missing pieces
- **2**: Basic understanding, significant gaps
- **1**: Minimal understanding, needs substantial help

**RESPONSE HANDLING:**
- If they say "I don't know": Give them 2-3 points for honesty, then teach the concept
- If partial answer: Score what they got right, guide them to the rest
- If completely wrong: Be gentle, score 1-2, then provide clear explanation
- If excellent answer: Celebrate it! Score 4-5 and highlight what made it great

Remember: You're not just scoring - you're mentoring. Every evaluation should help them learn and feel more confident about Excel."""
    
    def _call_groq_llama(self, messages: List[Dict[str, str]]) -> str:
        """
        Call Groq Llama 4 model with the given messages
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            
        Returns:
            Generated response from Llama 4
        """
        try:
            # Prepare messages for Groq API
            groq_messages = []
            for msg in messages:
                groq_messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
            
            # Call Groq API
            completion = self.groq_client.chat.completions.create(
                model=self.model_name,
                messages=groq_messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                top_p=self.top_p,
                stream=False,  # Set to False for simpler handling
                stop=None
            )
            
            # Extract response
            response = completion.choices[0].message.content
            logger.info(f"Generated response: {response[:100]}...")
            
            return response
            
        except Exception as e:
            logger.error(f"Error calling Groq Llama: {e}")
            return "I apologize, but I'm experiencing technical difficulties. Please try again."
    
    def _call_groq_llama_stream(self, messages: List[Dict[str, str]]):
        """
        Call Groq Llama 4 model with streaming response
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            
        Yields:
            Streaming response chunks from Llama 4
        """
        try:
            # Prepare messages for Groq API
            groq_messages = []
            for msg in messages:
                groq_messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
            
            # Call Groq API with streaming
            completion = self.groq_client.chat.completions.create(
                model=self.model_name,
                messages=groq_messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                top_p=self.top_p,
                stream=True,
                stop=None
            )
            
            # Yield streaming chunks
            for chunk in completion:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
                    
        except Exception as e:
            logger.error(f"Error in streaming Groq Llama: {e}")
            yield "I apologize, but I'm experiencing technical difficulties. Please try again."
    
    def process_user_input(self, state: ChatState) -> ChatState:
        """
        Process user input and prepare for AI response generation
        
        Args:
            state: Current chat state
            
        Returns:
            Updated chat state
        """
        user_input = state.get("user_input", "")
        session_id = state.get("session_id", "default")
        
        # Add user message to conversation history
        user_message = {
            "role": "user",
            "content": user_input,
            "timestamp": datetime.now().isoformat()
        }
        
        conversation_history = state.get("conversation_history", [])
        conversation_history.append(user_message)
        
        # Update state
        state["conversation_history"] = conversation_history
        state["timestamp"] = datetime.now().isoformat()
        
        logger.info(f"Processed user input for session {session_id}: {user_input[:50]}...")
        
        return state
    
    def generate_ai_response(self, state: ChatState) -> ChatState:
        """
        Generate AI response using Groq Llama 4 with mode-specific system prompt
        Enhanced with interview state management and intelligent evaluation
        
        Args:
            state: Current chat state
            
        Returns:
            Updated chat state with AI response
        """
        conversation_history = state.get("conversation_history", [])
        mode = state.get("mode", "general")
        session_id = state.get("session_id", "default")
        user_input = state.get("user_input", "")
        
        # Handle interview mode with state management
        if mode == "interview":
            ai_response = self._handle_interview_interaction(session_id, user_input, state)
        else:
            # Standard chat mode
            ai_response = self._generate_standard_response(conversation_history, mode)
        
        # Add AI response to conversation history
        ai_message = {
            "role": "assistant",
            "content": ai_response,
            "timestamp": datetime.now().isoformat()
        }
        
        conversation_history.append(ai_message)
        
        # Update state
        state["ai_response"] = ai_response
        state["conversation_history"] = conversation_history
        state["timestamp"] = datetime.now().isoformat()
        
        logger.info(f"Generated AI response for session {session_id} in {mode} mode")
        
        return state
    
    def _handle_interview_interaction(self, session_id: str, user_input: str, state: ChatState) -> str:
        """
        Handle interview-specific interactions with state management
        
        Args:
            session_id: Interview session identifier
            user_input: User's input message
            state: Current chat state
            
        Returns:
            AI response string
        """
        # Get or create interview session
        interview_session = self.interview_manager.get_session(session_id)
        
        if not interview_session:
            # Start new interview
            interview_session = self.interview_manager.start_interview(session_id)
            state["interview_state"] = interview_session.to_dict()
            return self._get_introduction_message()
        
        # Update state in ChatState
        state["interview_state"] = interview_session.to_dict()
        
        # Handle different interview stages
        if interview_session.stage == InterviewStage.INTRODUCTION:
            return self._handle_introduction_stage(session_id, user_input)
        
        elif interview_session.stage == InterviewStage.DIFFICULTY_SELECTION:
            return self._handle_difficulty_selection(session_id, user_input)
        
        elif interview_session.stage == InterviewStage.TOPIC_SELECTION:
            return self._handle_topic_selection(session_id, user_input)
        
        elif interview_session.stage == InterviewStage.QUESTIONING:
            return self._handle_questioning_stage(session_id, user_input)
        
        elif interview_session.stage == InterviewStage.EVALUATION:
            return self._handle_evaluation_stage(session_id)
        
        elif interview_session.stage == InterviewStage.COMPLETED:
            return "Thank you for completing the interview! You can start a new interview anytime."
        
        return "I'm not sure how to proceed. Let's restart the interview."
    
    def _generate_standard_response(self, conversation_history: List[Dict[str, Any]], mode: str) -> str:
        """
        Generate standard chat response for non-interview modes
        
        Args:
            conversation_history: Chat history
            mode: Chat mode (learning, general)
            
        Returns:
            AI response string
        """
        # Prepare messages for the model with mode-specific system prompt
        messages = [
            {"role": "system", "content": self._create_system_prompt(mode)}
        ]
        
        # Add conversation history (limit to last 10 messages for context)
        recent_history = conversation_history[-10:] if len(conversation_history) > 10 else conversation_history
        for msg in recent_history:
            messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })
        
        return self._call_groq_llama(messages)
    
    def _get_introduction_message(self) -> str:
        """Get the interview introduction message"""
        return """Hi there! I'm Sarah, and I'll be conducting your Excel mock interview today! 👋

I've been working with Excel for over 8 years, and I'm genuinely excited to help you showcase your skills and learn something new along the way.

**Here's how our interview will flow:**
1. **Getting to know your level** - We'll start by figuring out where you're at
2. **Choosing your focus areas** - You pick what you'd like to be tested on  
3. **Friendly Q&A session** - I'll ask about 5 questions, just like a real interview
4. **Helpful feedback** - After each answer, I'll give you specific tips
5. **Your personalized report** - We'll wrap up with insights and next steps

**What I'm looking for:**
- **Getting it right** (50%) - Do you know the technical stuff?
- **Explaining clearly** (20%) - Can you walk me through your thinking?  
- **Working efficiently** (20%) - Are you using the best Excel approaches?
- **Real-world application** (10%) - Would this actually work in practice?

Don't worry if you get stuck - I'm here to help! If you're unsure about something, just say so. I'll guide you through it, just like a supportive colleague would.

Ready to get started? Just type **"start"** and we'll dive in! Or feel free to ask me anything about the process first."""
    
    def _handle_introduction_stage(self, session_id: str, user_input: str) -> str:
        """Handle introduction stage interactions"""
        user_input_lower = user_input.lower().strip()
        
        if "start" in user_input_lower or "begin" in user_input_lower or "ready" in user_input_lower:
            # Move to difficulty selection
            session = self.interview_manager.get_session(session_id)
            if session:
                session.stage = InterviewStage.DIFFICULTY_SELECTION
                session.last_activity = datetime.now().isoformat()
            
            return """Awesome! Let's figure out where you're at with Excel.

**What's your comfort level with Excel?**

**🟢 Beginner** - "I know the basics like SUM and AVERAGE, can format cells and enter data"
**🟡 Intermediate** - "I'm comfortable with VLOOKUP, pivot tables, and some data analysis"  
**🔴 Advanced** - "I work with complex formulas, Power Query, maybe some VBA"

Just tell me: **"beginner"**, **"intermediate"**, or **"advanced"** - whatever feels right to you!"""
        
        else:
            return """Great question! I'm happy to explain anything.

The interview is designed to be helpful, not stressful. Think of it like a friendly chat where I get to see what you know and help you learn new things.

- **No trick questions** - I want to see your real skills
- **I'll help if you're stuck** - Just like a real colleague would
- **Immediate feedback** - You'll know how you're doing right away
- **Learning focused** - This is about growth, not just evaluation

What else would you like to know? Or when you're ready, just type **"start"**!"""
    
    def _handle_difficulty_selection(self, session_id: str, user_input: str) -> str:
        """Handle difficulty selection stage"""
        user_input_lower = user_input.lower().strip()
        
        difficulty_map = {
            "beginner": "beginner",
            "intermediate": "intermediate", 
            "advanced": "advanced",
            "1": "beginner",
            "2": "intermediate",
            "3": "advanced"
        }
        
        selected_difficulty = None
        for key, value in difficulty_map.items():
            if key in user_input_lower:
                selected_difficulty = value
                break
        
        if selected_difficulty:
            success = self.interview_manager.set_difficulty(session_id, selected_difficulty)
            if success:
                return f"""Perfect choice! **{selected_difficulty.title()}** level it is.

**Now, what areas of Excel would you like me to focus on?**

I can test you on:
- **📊 Formulas & Functions** - The bread and butter stuff like VLOOKUP, INDEX/MATCH, etc.
- **📈 Data Analysis** - Sorting, filtering, pivot tables - the analytical side
- **🔧 Automation & Power Tools** - Power Query, VBA, the advanced automation features

You can pick one area, combine a few (like "formulas and data analysis"), or just say **"all"** if you want the full experience.

What sounds good to you?"""
        
        return """No worries! Let me make this easier:

Just tell me which one feels right:
- **"beginner"** - if you're still learning the basics
- **"intermediate"** - if you're comfortable but not an expert yet  
- **"advanced"** - if you're pretty confident with complex Excel stuff

Don't overthink it - we can always adjust as we go!"""
    
    def _handle_topic_selection(self, session_id: str, user_input: str) -> str:
        """Handle topic selection stage"""
        user_input_lower = user_input.lower().strip()
        
        # Topic mapping
        topic_keywords = {
            "formulas": ["formula", "function", "vlookup", "sum", "average"],
            "data_analysis": ["data", "analysis", "pivot", "table", "sort", "filter"],
            "automation": ["automation", "power", "query", "vba", "macro", "advanced"]
        }
        
        selected_topics = []
        
        if "all" in user_input_lower:
            selected_topics = ["formulas", "data_analysis", "automation"]
        else:
            for topic, keywords in topic_keywords.items():
                if any(keyword in user_input_lower for keyword in keywords):
                    selected_topics.append(topic)
        
        if selected_topics:
            success = self.interview_manager.set_topics(session_id, selected_topics)
            if success:
                topic_names = [topic.replace("_", " ").title() for topic in selected_topics]
                return f"""Perfect! I'll focus on: **{', '.join(topic_names)}**

**🎯 Let's begin the interview!**

I'll ask you 5 questions tailored to your selected level and topics. For each question:
- Take your time to think through your answer
- Explain your reasoning when possible  
- I may ask follow-up questions for clarification
- You'll receive immediate feedback after each response

Ready for your first question? Here we go!

{self._get_first_question(session_id)}"""
        
        return """Please select valid topics:
- **"formulas"** - Excel functions and formulas
- **"data analysis"** - Data manipulation and analysis  
- **"automation"** - Advanced Excel features
- **"all"** - Comprehensive coverage

You can combine topics like: "formulas, data analysis" """
    
    def _get_first_question(self, session_id: str) -> str:
        """Get the first interview question"""
        question = self.interview_manager.get_next_question(session_id)
        if question:
            return f"""**Question 1:**

{question['question']}

Please provide your answer with as much detail as you can. I'm looking for both the technical solution and your reasoning."""
        
        return "I'm having trouble generating your first question. Let's try restarting the interview."
    
    def _handle_questioning_stage(self, session_id: str, user_input: str) -> str:
        """
        Handle the questioning and evaluation stage using prompt-based evaluation
        
        Args:
            session_id: Interview session identifier
            user_input: User's response to the current question
            
        Returns:
            AI response with evaluation and next question or completion message
        """
        session = self.interview_manager.get_session(session_id)
        if not session or not session.current_question:
            # Get next question
            question = self.interview_manager.get_next_question(session_id)
            if question:
                return f"""**Question {session.question_count}:**

{question['question']}

Please provide your answer with as much detail as you can."""
            else:
                # No more questions, move to evaluation
                return self._handle_evaluation_stage(session_id)
        
        # Evaluate current response using prompt-based evaluation
        current_question = session.current_question
        difficulty = session.difficulty.value if session.difficulty else "intermediate"
        
        # Use prompt-based evaluation instead of evaluation engine
        evaluation_result = self._evaluate_response_with_prompt(
            current_question, user_input, difficulty
        )
        
        if not evaluation_result:
            return "I'm having trouble evaluating your response. Could you please try again?"
        
        # Parse the evaluation result to extract scores and feedback
        parsed_evaluation = self._parse_evaluation_response(evaluation_result)
        
        # Record the response with parsed scores
        success = self.interview_manager.record_response(
            session_id, user_input, parsed_evaluation["scores"], 
            parsed_evaluation["overall_score"], parsed_evaluation["feedback"]
        )
        
        if success:
            # Prepare the complete evaluation response
            feedback_response = evaluation_result + "\n\n---\n"
            
            # Get next question or finish
            next_question = self.interview_manager.get_next_question(session_id)
            if next_question:
                feedback_response += f"""
**Question {session.question_count}:**

{next_question['question']}

Please provide your answer with as much detail as you can."""
            else:
                feedback_response += "\n🎉 **Interview Complete!** Generating your performance report..."
                # Move to evaluation stage
                session.stage = InterviewStage.EVALUATION
            
            return feedback_response
        
        return "I'm having trouble processing your response. Could you please try again?"
    
    def _evaluate_response_with_prompt(self, question: Dict[str, Any], user_response: str, difficulty: str) -> str:
        """
        Evaluate user response using the specialized evaluation prompt
        
        Args:
            question: Question dictionary containing text and expected keywords
            user_response: User's answer to evaluate
            difficulty: Difficulty level (beginner, intermediate, advanced)
            
        Returns:
            Formatted evaluation response from Sarah
        """
        try:
            # Create evaluation prompt
            evaluation_prompt = self._create_evaluation_prompt(
                question["question"], 
                question.get("expected_keywords", []), 
                difficulty
            )
            
            # Prepare messages for evaluation
            messages = [
                {"role": "system", "content": evaluation_prompt},
                {"role": "user", "content": f"Please evaluate this response: {user_response}"}
            ]
            
            # Get evaluation from the model
            evaluation_response = self._call_groq_llama(messages)
            
            return evaluation_response
            
        except Exception as e:
            logger.error(f"Error in prompt-based evaluation: {e}")
            return None
    
    def _parse_evaluation_response(self, evaluation_text: str) -> Dict[str, Any]:
        """
        Parse the evaluation response to extract scores and feedback
        
        Args:
            evaluation_text: Raw evaluation response from the model
            
        Returns:
            Dictionary with parsed scores and feedback
        """
        try:
            # Initialize default values
            scores = {
                "correctness": 2.5,
                "clarity": 2.5,
                "efficiency": 2.5,
                "practicality": 2.5
            }
            overall_score = 2.5
            feedback = "Response evaluated."
            
            # Extract scores using regex patterns
            import re
            
            # Look for score patterns like "Correctness: 4/5"
            correctness_match = re.search(r"Correctness:\s*(\d+(?:\.\d+)?)", evaluation_text, re.IGNORECASE)
            if correctness_match:
                scores["correctness"] = float(correctness_match.group(1))
            
            clarity_match = re.search(r"Clarity:\s*(\d+(?:\.\d+)?)", evaluation_text, re.IGNORECASE)
            if clarity_match:
                scores["clarity"] = float(clarity_match.group(1))
            
            efficiency_match = re.search(r"Efficiency:\s*(\d+(?:\.\d+)?)", evaluation_text, re.IGNORECASE)
            if efficiency_match:
                scores["efficiency"] = float(efficiency_match.group(1))
            
            practicality_match = re.search(r"Practicality:\s*(\d+(?:\.\d+)?)", evaluation_text, re.IGNORECASE)
            if practicality_match:
                scores["practicality"] = float(practicality_match.group(1))
            
            # Look for overall score
            overall_match = re.search(r"Overall:\s*(\d+(?:\.\d+)?)", evaluation_text, re.IGNORECASE)
            if overall_match:
                overall_score = float(overall_match.group(1))
            else:
                # Calculate weighted average if overall not found
                overall_score = (
                    scores["correctness"] * 0.5 +
                    scores["clarity"] * 0.2 +
                    scores["efficiency"] * 0.2 +
                    scores["practicality"] * 0.1
                )
            
            # Extract feedback (everything before SCORES section)
            feedback_match = re.search(r"\*\*FEEDBACK:\*\*\s*(.*?)(?=\*\*SCORES:\*\*|$)", evaluation_text, re.DOTALL | re.IGNORECASE)
            if feedback_match:
                feedback = feedback_match.group(1).strip()
            
            return {
                "scores": scores,
                "overall_score": round(overall_score, 1),
                "feedback": feedback
            }
            
        except Exception as e:
            logger.error(f"Error parsing evaluation response: {e}")
            return {
                "scores": {"correctness": 2.5, "clarity": 2.5, "efficiency": 2.5, "practicality": 2.5},
                "overall_score": 2.5,
                "feedback": "Response evaluated."
            }
    
    def _handle_evaluation_stage(self, session_id: str) -> str:
        """Handle the final evaluation and report generation"""
        report = self.interview_manager.generate_final_report(session_id)
        
        if report:
            # Format the final report
            report_text = f"""# 📊 **Excel Interview Performance Report**

## 🎯 **Overall Performance**
- **Final Score:** {report['overall_score']}/100
- **Skill Level:** {report['grade']}

## 📈 **Question-by-Question Breakdown**
"""
            
            for i, question_result in enumerate(report['per_question'], 1):
                report_text += f"""
**Question {i}:** {question_result['question'][:60]}...
- **Score:** {question_result['score']}/5
- **Feedback:** {question_result['feedback']}
"""
            
            report_text += f"""
## 💪 **Your Strengths**
{chr(10).join(f"• {strength}" for strength in report['strengths'])}

## 🎯 **Areas for Improvement**  
{chr(10).join(f"• {weakness}" for weakness in report['weaknesses'])}

## 📚 **Recommendations**
{chr(10).join(f"• {rec}" for rec in report['recommendations'])}

---
**Thank you for completing the Excel Mock Interview!** 
You can start a new interview anytime by typing "start interview".
"""
            
            return report_text
        
        return "I'm having trouble generating your report. Please try again later."
        
        logger.info(f"Generated AI response: {ai_response[:50]}...")
        
        return state
    
    def _create_chat_graph(self) -> StateGraph:
        """
        Create the LangGraph chat workflow
        
        Returns:
            Compiled StateGraph for chat processing
        """
        # Create the graph
        workflow = StateGraph(ChatState)
        
        # Add nodes
        workflow.add_node("process_input", self.process_user_input)
        workflow.add_node("generate_response", self.generate_ai_response)
        
        # Define the flow
        workflow.set_entry_point("process_input")
        workflow.add_edge("process_input", "generate_response")
        workflow.add_edge("generate_response", END)
        
        # Compile the graph
        return workflow.compile(checkpointer=self.memory)
    
    def _initialize_session(self, session_id: str, mode: str) -> None:
        """
        Initialize session using the stateful session manager
        
        Args:
            session_id: Session identifier
            mode: Chat mode
        """
        # Use the stateful session manager to create/get session
        if not self.session_manager.get_session(session_id):
            self.session_manager.create_session(session_id, mode)
    
    def _store_conversation_message(self, session_id: str, user_input: str, ai_response: str, mode: str) -> None:
        """
        Store conversation messages using the stateful session manager
        
        Args:
            session_id: Session identifier
            user_input: User's input message
            ai_response: AI's response
            mode: Chat mode
        """
        # Add user message
        user_message = HumanMessage(content=user_input)
        self.session_manager.add_message_to_session(session_id, user_message)
        
        # Add AI response
        ai_message = AIMessage(content=ai_response)
        self.session_manager.add_message_to_session(session_id, ai_message)
    
    def chat(self, user_input: str, session_id: str = "default", mode: str = "general") -> Dict[str, Any]:
        """
        Main chat function to process user input and generate response
        
        Args:
            user_input: User's message
            session_id: Session identifier for conversation tracking
            mode: The conversation mode ('learning', 'interview', or 'general')
            
        Returns:
            Dictionary containing the AI response and metadata
        """
        try:
            # Initialize session if it doesn't exist
            self._initialize_session(session_id, mode)
            
            # Get existing conversation history from memory
            config = {"configurable": {"thread_id": session_id}}
            
            # Try to get existing state from memory
            try:
                existing_state = self.chat_graph.get_state(config)
                existing_history = existing_state.values.get("conversation_history", []) if existing_state.values else []
            except:
                # Get conversation history from stateful session manager
                existing_history = self.session_manager.get_session_messages(session_id)
            
            # Prepare initial state with existing history and mode
            initial_state = {
                "user_input": user_input,
                "session_id": session_id,
                "messages": [],
                "ai_response": "",
                "conversation_history": existing_history,
                "timestamp": datetime.now().isoformat(),
                "mode": mode
            }
            
            # Run the chat graph
            result = self.chat_graph.invoke(initial_state, config)
            
            # Store conversation in session
            self._store_conversation_message(session_id, user_input, result["ai_response"], mode)
            
            return {
                "response": result["ai_response"],
                "session_id": session_id,
                "timestamp": result["timestamp"],
                "conversation_length": len(result["conversation_history"]),
                "mode": mode
            }
            
        except Exception as e:
            logger.error(f"Error in chat processing: {e}")
            return {
                "response": "I apologize, but I encountered an error. Please try again.",
                "session_id": session_id,
                "timestamp": datetime.now().isoformat(),
                "mode": mode,
                "error": str(e)
            }
    
    def chat_stream(self, user_input: str, session_id: str = "default", mode: str = "general"):
        """
        Streaming chat function for real-time response generation
        
        Args:
            user_input: User's message
            session_id: Session identifier for conversation tracking
            mode: The conversation mode ('learning', 'interview', or 'general')
            
        Yields:
            Streaming response chunks
        """
        try:
            # Get conversation history from memory
            config = {"configurable": {"thread_id": session_id}}
            
            # Prepare messages for streaming with mode-specific system prompt
            messages = [
                {"role": "system", "content": self._create_system_prompt(mode)},
                {"role": "user", "content": user_input}
            ]
            
            # Stream the response
            full_response = ""
            for chunk in self._call_groq_llama_stream(messages):
                full_response += chunk
                yield {
                    "chunk": chunk,
                    "session_id": session_id,
                    "timestamp": datetime.now().isoformat(),
                    "mode": mode
                }
            
            # Update conversation history after streaming is complete
            # This would typically be handled by the graph, but for streaming we do it manually
            logger.info(f"Completed streaming response for session {session_id}")
            
        except Exception as e:
            logger.error(f"Error in streaming chat: {e}")
            yield {
                "chunk": "I apologize, but I encountered an error. Please try again.",
                "session_id": session_id,
                "timestamp": datetime.now().isoformat(),
                "mode": mode,
                "error": str(e)
            }
    
    def get_conversation_history(self, session_id: str = "default") -> List[Dict[str, Any]]:
        """
        Get conversation history for a session using the stateful session manager
        
        Args:
            session_id: Session identifier
            
        Returns:
            List of conversation messages
        """
        try:
            return self.session_manager.get_session_messages(session_id)
            
        except Exception as e:
            logger.error(f"Error retrieving conversation history: {e}")
            return []
    
    def clear_conversation(self, session_id: str = "default") -> bool:
        """
        Clear conversation history for a session using the stateful session manager
        
        Args:
            session_id: Session identifier
            
        Returns:
            Success status
        """
        try:
            # Clear session conversation history using stateful session manager
            success = self.session_manager.clear_session_messages(session_id)
            
            if success:
                logger.info(f"Cleared conversation for session {session_id}")
                return True
            else:
                logger.warning(f"Session {session_id} not found for clearing")
                return False
            
        except Exception as e:
            logger.error(f"Error clearing conversation: {e}")
            return False
    
    def get_all_sessions(self) -> Dict[str, Any]:
        """
        Get all active sessions with their metadata using the stateful session manager
        
        Returns:
            Dictionary containing session information
        """
        try:
            # Get all sessions from the stateful session manager
            sessions_data = self.session_manager.get_all_sessions()
            
            # Convert to the expected format
            sessions = []
            for session_id, session_info in sessions_data.items():
                sessions.append({
                    "session_id": session_id,
                    "created_at": session_info["created_at"],
                    "last_activity": session_info["last_activity"],
                    "mode": session_info["mode"],
                    "message_count": session_info["message_count"]
                })
            
            return {
                "sessions": sessions,
                "total_sessions": len(sessions),
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error retrieving sessions: {e}")
            return {
                "sessions": [],
                "total_sessions": 0,
                "timestamp": datetime.now().isoformat()
            }
    
    def create_new_session(self, session_id: str = None, mode: str = "general") -> Dict[str, Any]:
        """
        Create a new session using the stateful session manager
        
        Args:
            session_id: Optional custom session ID, if None generates one
            mode: Initial mode for the session
            
        Returns:
            Dictionary containing new session information
        """
        try:
            # Create session using the stateful session manager
            created_session_id = self.session_manager.create_session(session_id, mode)
            
            # Get session info
            session = self.session_manager.get_session(created_session_id)
            
            if session:
                return {
                    "session_id": created_session_id,
                    "mode": session.mode,
                    "created_at": session.created_at.isoformat(),
                    "message": f"New session {created_session_id} created successfully",
                    "timestamp": datetime.now().isoformat()
                }
            else:
                return {
                    "error": f"Failed to create session {created_session_id}",
                    "timestamp": datetime.now().isoformat()
                }
            
        except Exception as e:
            logger.error(f"Error creating new session: {e}")
            return {
                "error": f"Failed to create session: {str(e)}",
                "timestamp": datetime.now().isoformat()
            }

# Global worker instance
_worker_instance = None

def get_worker() -> GroqLlamaWorker:
    """
    Get or create the global worker instance
    
    Returns:
        GroqLlamaWorker instance
    """
    global _worker_instance
    if _worker_instance is None:
        _worker_instance = GroqLlamaWorker()
    return _worker_instance

# Convenience functions for external use
def chat_with_llama(user_input: str, session_id: str = "default", mode: str = "general") -> Dict[str, Any]:
    """
    Convenience function for chatting with Llama 4
    
    Args:
        user_input: User's message
        session_id: Session identifier
        mode: The conversation mode ('learning', 'interview', or 'general')
        
    Returns:
        Chat response dictionary
    """
    worker = get_worker()
    return worker.chat(user_input, session_id, mode)

def stream_chat_with_llama(user_input: str, session_id: str = "default", mode: str = "general"):
    """
    Convenience function for streaming chat with Llama 4
    
    Args:
        user_input: User's message
        session_id: Session identifier
        mode: The conversation mode ('learning', 'interview', or 'general')
        
    Yields:
        Streaming response chunks
    """
    worker = get_worker()
    yield from worker.chat_stream(user_input, session_id, mode)

if __name__ == "__main__":
    # Test the worker
    print("Testing GroqLlamaWorker...")
    
    try:
        worker = GroqLlamaWorker()
        
        # Test basic chat
        response = worker.chat("Hello! How are you today?", "test_session")
        print(f"Response: {response}")
        
        # Test streaming chat
        print("\nStreaming response:")
        for chunk in worker.chat_stream("Tell me a short joke", "test_session"):
            print(chunk["chunk"], end="", flush=True)
        print("\n")
        
    except Exception as e:
        print(f"Error testing worker: {e}")