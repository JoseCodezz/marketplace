import { useEffect, useState } from "react";
import { Link, Navigate } from "react-router-dom";
import { getConversations, getCurrentUser, type Conversation } from "../api";

export default function MessagesPage() {
    const user = getCurrentUser()
    const [conversations, setConversations] = useState<Conversation[]>([])

    const userId = user?.user_id
    useEffect(() => {
        if (!userId) return
        getConversations(userId)
        .then(data => setConversations(data))
    }, [userId])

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
        </main>
    )
}