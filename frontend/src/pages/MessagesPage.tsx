import { useEffect, useState } from "react";
import { Link, Navigate, useParams } from "react-router-dom";
import { getConversations, getCurrentUser,getMessages, type Conversation, type Message } from "../api";

export default function MessagesPage() {
    const user = getCurrentUser()
    const { id } = useParams()
    const [conversations, setConversations] = useState<Conversation[]>([])
    const [messages, setMessages] = useState<Message[]>([])

    const userId = user?.user_id
    useEffect(() => {
        if (!userId) return
        getConversations(userId)
        .then(data => setConversations(data))
    }, [userId])
    useEffect(() => {
        if(!id) return
        getMessages(Number(id)).then(data => setMessages(data))
    }, [id])

    if (!user){
        return <Navigate to="/login" replace />
    }
    return (
        <main className="container py-4">
            <h1 className="h3 mb-3">Messages</h1>
            <div className="list-group">
                    {conversations.map(convo => (
                        <Link key={convo.conversation_id} to={`/messages/${convo.conversation_id}`} className="list-group-item list-group-item-action">
                            Listing #{convo.listing_id}
                        </Link>
                    ))}
                </div>
                {id && (
                    <div className="mt-4">
                        {messages.map(msg => (
                            <p key={msg.message_id}>
                                <strong>{msg.sender_id === user.user_id ? "You":"Them"}:</strong> {msg.text}
                            </p>
                        ))}
                    </div>
                )}
        </main>
    )
}