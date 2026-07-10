import { BrowserRouter, Route, Routes } from 'react-router-dom'
import NotFound from '../../pages/NotFound'
import ChatPage from '../../pages/chatpage/ChatPage'
import AgenteTic from '../../pages/agent-page/agente-tic/AgenteTic'
import AgenteTicSSE from '../../pages/agent-page/agente-tic/AgenteTicSSE'

const CustomRoutes = () => {
    return (
        <BrowserRouter>
            <Routes>
                <Route
                    path='/'
                    element={<ChatPage />}
                />
                <Route
                    path='/share'
                    element={<ChatPage />}
                />
                <Route
                    path='/chat/:chat_id'
                    element={<ChatPage />}
                />
                <Route
                    path='/agent/tic'
                    element={<AgenteTic />}
                />
                <Route
                    path='/agent/tic/sse'
                    element={<AgenteTicSSE />}
                />
                <Route
                    path='/agent/:agent_id'
                    element={<ChatPage />}
                />
                <Route
                    path='/agent/:agent_id/chat/:chat_id'
                    element={<ChatPage />}
                />
                <Route
                    path='/novidades'
                    element={<ChatPage />}
                />
                <Route
                    path='*'
                    element={<NotFound />}
                />
            </Routes>
        </BrowserRouter>
    )
}

export default CustomRoutes
