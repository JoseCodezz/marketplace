import { useEffect, useState, useRef, type SubmitEvent } from "react";
import { Link, Navigate, useParams } from "react-router-dom";
import { getConversations, getCurrentUser,getMessages, sendMessage,markRead, type Conversation, type Message } from "../api";

export default function MessagesPage() {
    const user = getCurrentUser()
    const { id } = useParams()
    const [conversations, setConversations] = useState<Conversation[]>([])
    const [messages, setMessages] = useState<Message[]>([])
    const [text, setText] = useState("")
    const bottomRef = useRef<HTMLDivElement>(null)

    const userId = user?.user_id
    const openConvo = conversations.find(c => c.conversation_id === Number(id))
    useEffect(() => {
        if (!userId) return
        getConversations(userId)
        .then(data => setConversations(data))
    }, [userId])
    useEffect(() => {
        if(!id || !userId) return

        const load = () => {
            getMessages(Number(id)).then(data => setMessages(data))
            markRead(Number(id), userId)
        }
        load()
        const timer = setInterval(load, 3000)
        return () => clearInterval(timer)
    }, [id, userId])
    useEffect(() => {
        bottomRef.current?.scrollIntoView({behavior:"smooth"})
    }, [messages])
    async function handleSend(event: SubmitEvent<HTMLFormElement>){
        event.preventDefault()
        if(!text.trim() || !user) return
        const newMsg = await sendMessage(Number(id), user.user_id, text)
        setMessages(prev => [...prev, newMsg])
        setText("")
    }

    if (!user){
        return <Navigate to="/login" replace />
    }
    return (
        <main className="container py-4">
            <h1 className="h3 mb-3">Messages</h1>
            <div className="row border rounded" style={{height:"70vh"}}>
                {/*LEFT: conversation list*/}
                <div className="col-md-4 border-end p-0 overflow-auto h-100">
                    <div className="list-group list-group-flush">
                        {conversations.length === 0 && <p className="text-muted p-3">No 
                            conversations yet.</p>}
                        {conversations.map(convo => (
                        <Link key={convo.conversation_id} to={`/messages/${convo.conversation_id}`} className={`list-group-item list-group-item-action ${convo.conversation_id === Number(id) ? "active" : ""}`}>
                            <div className="fw-semibold">
                                {convo.buyer_id === user.user_id ? convo.seller_name : convo.buyer_name}
                            </div>
                            <div className="small text-muted">{convo.listing_title}</div>
                        </Link>
                    ))}
                    </div>
                </div>
                {/*RIGHT: the open chat*/}
                <div className="col-md-8 d-flex flex-column h-100 p-0">
                    {id ? (
                        <>
                        <div className="border-bottom p-3 fw-semibold">
                            {openConvo?.buyer_id === user.user_id ? openConvo?.seller_name : openConvo?.buyer_name}
<span className="text-muted fw-normal"> · {openConvo?.listing_title}</span>
                        </div>
                        <div className="flex-grow-1 overflow-auto p-3">
                            {messages.length === 0 && <p className="text-muted p-3">No messages yet. Say hi!</p>}
                            {messages.map(msg => (
                                <div key={msg.message_id} className={`d-flex mb-2 ${msg.sender_id === user.user_id ? "justify-content-end" : "justify-content-start"}`}>
                                    <div className={`px-3 py-2 rounded-3 ${msg.sender_id === user.user_id ? "bg-primary text-white" : "bg-body-secondary"}`}>
                                        {msg.text}
                                    </div>
                                </div>
                                ))}
                                <div ref={bottomRef} />
                        </div>
                        <form onSubmit={handleSend} className="d-flex gap-2 p-3 border-top">
                            <input
                                className="form-control"
                                value={text}
                                onChange={e => setText(e.target.value)}
                                placeholder="Type a message"
                                />
                                <button className="btn btn-primary" type="submit">Send</button>
                        </form>
                            </>
                    ) : (
                        <p className="m-auto text-muted"> Select a conversation</p>
                    )}
                </div>
            </div>
        </main>
    )
}