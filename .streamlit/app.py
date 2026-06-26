"""
Streamlit Demo Application for Sarova Hotel Chatbot
Author: Cavin Otieno
Description: Alternative web interface using Streamlit for quick deployment
"""

import streamlit as st
import os
import random

# Page configuration
st.set_page_config(
    page_title="Sarova Hilltop Hotel - Virtual Concierge",
    page_icon="🏨",
    layout="centered"
)

# Hotel data
HOTEL_DATA = {
    "name": "Sarova Hilltop Hotel",
    "location": "Nairobi, Kenya",
    "phone": "+254 20 123 4567",
    "check_in": "14:00 (2:00 PM)",
    "check_out": "12:00 (12:00 PM)",
    "restaurants": [
        "The Panorama Restaurant - International cuisine with panoramic views",
        "Tastes of Kenya - Authentic Kenyan dishes",
        "The Coffee Lounge - Premium Kenyan coffee",
        "The Rooftop Bar - Cocktails with sunset views"
    ],
    "attractions": [
        "Nairobi National Museum - 3 km",
        "Kenyatta International Conference Centre - 4 km",
        "Village Market Shopping Mall - 2 km",
        "Nairobi National Park - 15 km",
        "Giraffe Centre - 8 km",
        "Karen Blixen Museum - 6 km"
    ],
    "amenities": [
        "Free Wi-Fi", "Spa & Wellness", "Fitness Center",
        "Swimming Pool", "Business Center", "Airport Shuttle"
    ]
}

# Mock responses for demo
MOCK_RESPONSES = {
    "check-in": f"Check-in time is {HOTEL_DATA['check_in']} and check-out is {HOTEL_DATA['check_out']}.",
    "restaurant": "We have several dining options:\n\n" + "\n".join([f"- {r}" for r in HOTEL_DATA['restaurants']]),
    "attraction": "Nearby attractions include:\n\n" + "\n".join([f"- {a}" for a in HOTEL_DATA['attractions']]),
    "amenity": "Our amenities include:\n\n" + "\n".join([f"- {a}" for a in HOTEL_DATA['amenities']]),
    "contact": f"Contact us at:\n- Phone: {HOTEL_DATA['phone']}\n- Email: reservations@sarovahilltop.com",
    "swahili": "Jambo! Karibu sana! Welcome to Sarova Hilltop Hotel!",
    "safari": "We offer safari packages to Amboseli, Maasai Mara, Mount Kenya, and Lake Nakuru. Contact our tours desk for booking!",
    "default": "Thank you for your question! How may I assist you further with your stay at Sarova Hilltop Hotel?"
}

def get_mock_response(question):
    """Generate a mock response based on keywords."""
    q = question.lower()

    if any(word in q for word in ['check-in', 'check in', 'check-out', 'check out', 'checkout']):
        return MOCK_RESPONSES['check-in']
    elif any(word in q for word in ['restaurant', 'food', 'dining', 'eat']):
        return MOCK_RESPONSES['restaurant']
    elif any(word in q for word in ['attraction', 'nearby', 'visit', 'tour']):
        return MOCK_RESPONSES['attraction']
    elif any(word in q for word in ['amenity', 'facility', 'service']):
        return MOCK_RESPONSES['amenity']
    elif any(word in q for word in ['contact', 'phone', 'email']):
        return MOCK_RESPONSES['contact']
    elif any(word in q for word in ['jambo', 'karibu', 'habari', 'swahili']):
        return MOCK_RESPONSES['swahili']
    elif any(word in q for word in ['safari', 'tour']):
        return MOCK_RESPONSES['safari']
    else:
        return MOCK_RESPONSES['default']

# Initialize session state
if 'messages' not in st.session_state:
    st.session_state.messages = []

if 'initialized' not in st.session_state:
    st.session_state.initialized = True
    welcome = {
        "role": "assistant",
        "content": f"Karibu! Welcome to {HOTEL_DATA['name']}!\n\nI'm Sam, your virtual concierge. How may I assist you today?\n\nI can help with:\n- Check-in/check-out times\n- Restaurant reservations\n- Local attractions\n- Safari packages\n- Hotel amenities"
    }
    st.session_state.messages.append(welcome)

# Custom CSS
st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #1a3a2f 0%, #2d5a3d 100%);
}
.chat-message {
    padding: 1rem;
    border-radius: 0.5rem;
    margin-bottom: 0.5rem;
    display: flex;
    align-items: flex-start;
    gap: 0.75rem;
}
.chat-message.user {
    background: #1a3a2f;
    color: white;
    flex-direction: row-reverse;
}
.chat-message.assistant {
    background: white;
    color: #3d3a37;
}
.avatar {
    width: 2rem;
    height: 2rem;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: bold;
    flex-shrink: 0;
}
.avatar.user {
    background: #2d5a3d;
    color: white;
}
.avatar.assistant {
    background: #c9a962;
    color: white;
}
.message-content {
    flex: 1;
    line-height: 1.5;
}
</style>
""", unsafe_allow_html=True)

# Header
st.markdown(f"""
<div style="background: white; padding: 1.5rem; border-radius: 1rem; margin-bottom: 1rem; text-align: center;">
    <h1 style="color: #1a3a2f; margin: 0;">🏨 {HOTEL_DATA['name']}</h1>
    <p style="color: #9a9590; margin: 0.5rem 0 0 0;">{HOTEL_DATA['location']}</p>
</div>
""", unsafe_allow_html=True)

# Chat interface
chat_container = st.container()

with chat_container:
    for message in st.session_state.messages:
        role = message["role"]
        content = message["content"]

        avatar = "Y" if role == "user" else "S"
        avatar_class = "user" if role == "user" else "assistant"

        st.markdown(f"""
        <div class="chat-message {role}">
            <div class="avatar {avatar_class}">{avatar}</div>
            <div class="message-content">{content}</div>
        </div>
        """, unsafe_allow_html=True)

# Quick actions
st.markdown("#### Quick Actions")
cols = st.columns(4)
quick_actions = [
    ("Check-in/out", "What are the check-in and check-out times?"),
    ("Restaurants", "Tell me about your restaurants"),
    ("Attractions", "What nearby attractions can I visit?"),
    ("Safari", "Tell me about safari packages")
]

for i, (label, question) in enumerate(quick_actions):
    if cols[i].button(label, use_container_width=True):
        st.session_state.messages.append({"role": "user", "content": question})
        response = get_mock_response(question)
        st.session_state.messages.append({"role": "assistant", "content": response})
        st.rerun()

# Chat input
if prompt := st.chat_input("Type your message..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    response = get_mock_response(prompt)
    st.session_state.messages.append({"role": "assistant", "content": response})
    st.rerun()

# Clear chat button
if st.button("Clear Chat"):
    st.session_state.messages = []
    welcome = {
        "role": "assistant",
        "content": f"Karibu! Welcome to {HOTEL_DATA['name']}!\n\nI'm Sam, your virtual concierge. How may I assist you today?"
    }
    st.session_state.messages.append(welcome)
    st.rerun()

# Footer
st.markdown("---")
st.markdown(f"""
<div style="text-align: center; color: rgba(255,255,255,0.7); font-size: 0.8rem;">
    <p>{HOTEL_DATA['name']} | Westlands, Nairobi | <a href="tel:{HOTEL_DATA['phone']}">{HOTEL_DATA['phone']}</a></p>
    <p>Karibu Sana! 🌍</p>
</div>
""", unsafe_allow_html=True)
