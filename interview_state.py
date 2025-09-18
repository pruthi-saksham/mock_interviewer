#!/usr/bin/env python3
"""
interview_state.py - Interview State Management System

This module manages the interview state, tracking progress, questions asked,
user responses, and evaluation scores throughout the interview process.
"""

import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from enum import Enum
from dataclasses import dataclass, asdict

logger = logging.getLogger(__name__)

class InterviewStage(Enum):
    """Enumeration of interview stages"""
    INTRODUCTION = "introduction"
    DIFFICULTY_SELECTION = "difficulty_selection"
    TOPIC_SELECTION = "topic_selection"
    QUESTIONING = "questioning"
    EVALUATION = "evaluation"
    COMPLETED = "completed"

class DifficultyLevel(Enum):
    """Enumeration of difficulty levels"""
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"

@dataclass
class QuestionResponse:
    """Data structure for storing question and response pairs"""
    question_id: str
    question_text: str
    expected_keywords: List[str]
    user_response: str
    follow_up_count: int
    scores: Dict[str, float]  # correctness, clarity, efficiency, practicality
    final_score: float
    feedback: str
    timestamp: str

@dataclass
class InterviewSession:
    """Data structure for managing interview session state"""
    session_id: str
    stage: InterviewStage
    difficulty: Optional[DifficultyLevel]
    selected_topics: List[str]
    question_count: int
    max_questions: int
    current_question: Optional[Dict[str, Any]]
    responses: List[QuestionResponse]
    overall_scores: List[float]
    start_time: str
    last_activity: str
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert session to dictionary for JSON serialization"""
        return {
            'session_id': self.session_id,
            'stage': self.stage.value,
            'difficulty': self.difficulty.value if self.difficulty else None,
            'selected_topics': self.selected_topics,
            'question_count': self.question_count,
            'max_questions': self.max_questions,
            'current_question': self.current_question,
            'responses': [asdict(response) for response in self.responses],
            'overall_scores': self.overall_scores,
            'start_time': self.start_time,
            'last_activity': self.last_activity
        }

class InterviewStateManager:
    """
    Manages interview state and progression for Excel mock interviews
    """
    
    def __init__(self):
        """Initialize the interview state manager"""
        self.sessions: Dict[str, InterviewSession] = {}
        self.question_bank = self._load_question_bank()
        logger.info("InterviewStateManager initialized")
    
    def _load_question_bank(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Load question bank organized by difficulty and topic
        
        Returns:
            Dictionary containing questions organized by difficulty and topic
        """
        return {
            "beginner": {
                "formulas": [
                    {
                        "id": "b_f_001",
                        "question": "How would you calculate the sum of values in cells A1 to A10?",
                        "expected_keywords": ["SUM", "A1:A10", "=SUM(A1:A10)"],
                        "topic": "Basic Formulas"
                    },
                    {
                        "id": "b_f_002", 
                        "question": "What formula would you use to find the average of numbers in range B1:B5?",
                        "expected_keywords": ["AVERAGE", "B1:B5", "=AVERAGE(B1:B5)"],
                        "topic": "Basic Formulas"
                    }
                ],
                "data_analysis": [
                    {
                        "id": "b_d_001",
                        "question": "How would you sort data in Excel by a specific column?",
                        "expected_keywords": ["Data tab", "Sort", "column header", "ascending", "descending"],
                        "topic": "Data Management"
                    }
                ]
            },
            "intermediate": {
                "formulas": [
                    {
                        "id": "i_f_001",
                        "question": "Explain how VLOOKUP works and provide an example formula.",
                        "expected_keywords": ["VLOOKUP", "lookup_value", "table_array", "col_index_num", "FALSE", "TRUE"],
                        "topic": "Lookup Functions"
                    },
                    {
                        "id": "i_f_002",
                        "question": "How would you use INDEX and MATCH together as an alternative to VLOOKUP?",
                        "expected_keywords": ["INDEX", "MATCH", "array", "lookup_value", "lookup_array"],
                        "topic": "Lookup Functions"
                    }
                ],
                "pivot_tables": [
                    {
                        "id": "i_p_001",
                        "question": "Describe the steps to create a pivot table from a data range.",
                        "expected_keywords": ["Insert", "PivotTable", "data range", "rows", "columns", "values", "filters"],
                        "topic": "Pivot Tables"
                    }
                ]
            },
            "advanced": {
                "formulas": [
                    {
                        "id": "a_f_001",
                        "question": "How would you create a dynamic array formula using XLOOKUP with multiple criteria?",
                        "expected_keywords": ["XLOOKUP", "dynamic array", "multiple criteria", "spill range"],
                        "topic": "Advanced Formulas"
                    }
                ],
                "automation": [
                    {
                        "id": "a_a_001",
                        "question": "Explain how you would use Power Query to transform and clean data from multiple sources.",
                        "expected_keywords": ["Power Query", "Data tab", "Get Data", "transform", "merge", "append"],
                        "topic": "Automation & Power Tools"
                    }
                ]
            }
        }
    
    def start_interview(self, session_id: str) -> InterviewSession:
        """
        Start a new interview session
        
        Args:
            session_id: Unique identifier for the interview session
            
        Returns:
            New interview session object
        """
        current_time = datetime.now().isoformat()
        
        session = InterviewSession(
            session_id=session_id,
            stage=InterviewStage.INTRODUCTION,
            difficulty=None,
            selected_topics=[],
            question_count=0,
            max_questions=5,  # Default to 5 questions
            current_question=None,
            responses=[],
            overall_scores=[],
            start_time=current_time,
            last_activity=current_time
        )
        
        self.sessions[session_id] = session
        logger.info(f"Started new interview session: {session_id}")
        return session
    
    def set_difficulty(self, session_id: str, difficulty: str) -> bool:
        """
        Set the difficulty level for an interview session
        
        Args:
            session_id: Interview session identifier
            difficulty: Difficulty level (beginner, intermediate, advanced)
            
        Returns:
            True if successful, False otherwise
        """
        if session_id not in self.sessions:
            return False
        
        try:
            self.sessions[session_id].difficulty = DifficultyLevel(difficulty.lower())
            self.sessions[session_id].stage = InterviewStage.TOPIC_SELECTION
            self.sessions[session_id].last_activity = datetime.now().isoformat()
            logger.info(f"Set difficulty to {difficulty} for session {session_id}")
            return True
        except ValueError:
            logger.error(f"Invalid difficulty level: {difficulty}")
            return False
    
    def set_topics(self, session_id: str, topics: List[str]) -> bool:
        """
        Set selected topics for the interview
        
        Args:
            session_id: Interview session identifier
            topics: List of selected topics
            
        Returns:
            True if successful, False otherwise
        """
        if session_id not in self.sessions:
            return False
        
        self.sessions[session_id].selected_topics = topics
        self.sessions[session_id].stage = InterviewStage.QUESTIONING
        self.sessions[session_id].last_activity = datetime.now().isoformat()
        logger.info(f"Set topics {topics} for session {session_id}")
        return True
    
    def get_next_question(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Get the next question for the interview
        
        Args:
            session_id: Interview session identifier
            
        Returns:
            Next question dictionary or None if no more questions
        """
        if session_id not in self.sessions:
            return None
        
        session = self.sessions[session_id]
        
        # Check if we've reached the maximum number of questions
        if session.question_count >= session.max_questions:
            session.stage = InterviewStage.EVALUATION
            return None
        
        # Get questions based on difficulty and topics
        difficulty_key = session.difficulty.value
        available_questions = []
        
        for topic in session.selected_topics:
            topic_key = topic.lower().replace(" ", "_").replace("&", "").replace("tables", "tables")
            if topic_key in self.question_bank[difficulty_key]:
                available_questions.extend(self.question_bank[difficulty_key][topic_key])
        
        # If no topic-specific questions, get all questions for the difficulty
        if not available_questions:
            for topic_questions in self.question_bank[difficulty_key].values():
                available_questions.extend(topic_questions)
        
        # Filter out already asked questions
        asked_question_ids = [response.question_id for response in session.responses]
        remaining_questions = [q for q in available_questions if q["id"] not in asked_question_ids]
        
        if not remaining_questions:
            session.stage = InterviewStage.EVALUATION
            return None
        
        # Select the next question (for now, just take the first one)
        next_question = remaining_questions[0]
        session.current_question = next_question
        session.question_count += 1
        session.last_activity = datetime.now().isoformat()
        
        logger.info(f"Generated question {session.question_count} for session {session_id}")
        return next_question
    
    def record_response(self, session_id: str, user_response: str, 
                       scores: Dict[str, float], final_score: float, 
                       feedback: str) -> bool:
        """
        Record a user's response and evaluation
        
        Args:
            session_id: Interview session identifier
            user_response: User's answer to the question
            scores: Individual score components
            final_score: Overall score for the response
            feedback: Feedback text for the response
            
        Returns:
            True if successful, False otherwise
        """
        if session_id not in self.sessions:
            return False
        
        session = self.sessions[session_id]
        if not session.current_question:
            return False
        
        response = QuestionResponse(
            question_id=session.current_question["id"],
            question_text=session.current_question["question"],
            expected_keywords=session.current_question["expected_keywords"],
            user_response=user_response,
            follow_up_count=0,  # Will be updated if follow-ups occur
            scores=scores,
            final_score=final_score,
            feedback=feedback,
            timestamp=datetime.now().isoformat()
        )
        
        session.responses.append(response)
        session.overall_scores.append(final_score)
        session.current_question = None
        session.last_activity = datetime.now().isoformat()
        
        logger.info(f"Recorded response for session {session_id}, score: {final_score}")
        return True
    
    def generate_final_report(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Generate the final interview report
        
        Args:
            session_id: Interview session identifier
            
        Returns:
            Final report dictionary or None if session not found
        """
        if session_id not in self.sessions:
            return None
        
        session = self.sessions[session_id]
        
        # Calculate overall score (0-100)
        if session.overall_scores:
            overall_score = int((sum(session.overall_scores) / len(session.overall_scores)) * 20)  # Convert 0-5 to 0-100
        else:
            overall_score = 0
        
        # Determine grade based on overall score
        if overall_score >= 80:
            grade = "Advanced"
        elif overall_score >= 60:
            grade = "Intermediate"
        else:
            grade = "Beginner"
        
        # Generate per-question details
        per_question = []
        for response in session.responses:
            per_question.append({
                "question": response.question_text,
                "score": int(response.final_score),
                "reason": f"Scored {response.final_score}/5 based on correctness, clarity, efficiency, and practicality",
                "feedback": response.feedback
            })
        
        # Analyze strengths and weaknesses
        strengths = []
        weaknesses = []
        recommendations = []
        
        avg_scores = {
            "correctness": sum(r.scores.get("correctness", 0) for r in session.responses) / len(session.responses) if session.responses else 0,
            "clarity": sum(r.scores.get("clarity", 0) for r in session.responses) / len(session.responses) if session.responses else 0,
            "efficiency": sum(r.scores.get("efficiency", 0) for r in session.responses) / len(session.responses) if session.responses else 0,
            "practicality": sum(r.scores.get("practicality", 0) for r in session.responses) / len(session.responses) if session.responses else 0
        }
        
        # Identify strengths (scores >= 4.0)
        for criterion, score in avg_scores.items():
            if score >= 4.0:
                strengths.append(f"Strong {criterion} in Excel solutions")
        
        # Identify weaknesses (scores < 3.0)
        for criterion, score in avg_scores.items():
            if score < 3.0:
                weaknesses.append(f"Needs improvement in {criterion}")
                recommendations.append(f"Practice exercises focusing on {criterion} in Excel")
        
        # Add general recommendations based on difficulty and performance
        if overall_score < 60:
            recommendations.append("Review basic Excel functions and formulas")
            recommendations.append("Practice with Excel tutorials and guided exercises")
        elif overall_score < 80:
            recommendations.append("Explore advanced Excel features like pivot tables and advanced formulas")
            recommendations.append("Work on optimizing formula efficiency and readability")
        
        session.stage = InterviewStage.COMPLETED
        session.last_activity = datetime.now().isoformat()
        
        report = {
            "overall_score": overall_score,
            "grade": grade,
            "per_question": per_question,
            "strengths": strengths if strengths else ["Completed the interview"],
            "weaknesses": weaknesses if weaknesses else ["Continue practicing to improve"],
            "recommendations": recommendations if recommendations else ["Keep practicing Excel skills"]
        }
        
        logger.info(f"Generated final report for session {session_id}, overall score: {overall_score}")
        return report
    
    def get_session(self, session_id: str) -> Optional[InterviewSession]:
        """
        Get interview session by ID
        
        Args:
            session_id: Interview session identifier
            
        Returns:
            Interview session or None if not found
        """
        return self.sessions.get(session_id)
    
    def get_session_state(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Get current session state as dictionary
        
        Args:
            session_id: Interview session identifier
            
        Returns:
            Session state dictionary or None if not found
        """
        session = self.sessions.get(session_id)
        return session.to_dict() if session else None