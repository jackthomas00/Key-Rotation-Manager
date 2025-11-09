import { BrowserRouter as Router, Routes, Route, useNavigate } from 'react-router-dom';
import { AppShell, Navbar, Header, Title, Group, Button } from '@mantine/core';
import { IconKey, IconUsers, IconHome } from '@tabler/icons-react';
import GroupsPage from './pages/GroupsPage';
import UsersPage from './pages/UsersPage';
import GroupDetailPage from './pages/GroupDetailPage';

function NavLink({ to, icon, label }) {
  const navigate = useNavigate();
  return (
    <Button
      variant="subtle"
      leftSection={icon}
      fullWidth
      justify="flex-start"
      onClick={() => navigate(to)}
      style={{ marginBottom: '8px' }}
    >
      {label}
    </Button>
  );
}

function HomePage() {
  return (
    <div>
      <Title order={2} mb="md">Welcome</Title>
      <p>Manage encrypted groups with automatic key rotation when users join or leave.</p>
    </div>
  );
}

function AppLayout() {
  return (
    <AppShell
      navbar={
        <Navbar width={{ base: 200 }} p="md">
          <Navbar.Section>
            <NavLink to="/" icon={<IconHome />} label="Home" />
            <NavLink to="/groups" icon={<IconKey />} label="Groups" />
            <NavLink to="/users" icon={<IconUsers />} label="Users" />
          </Navbar.Section>
        </Navbar>
      }
      header={
        <Header height={60} p="md">
          <Group justify="space-between">
            <Title order={3}>Multi-User Key Rotation Manager</Title>
          </Group>
        </Header>
      }
    >
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/groups" element={<GroupsPage />} />
        <Route path="/groups/:id" element={<GroupDetailPage />} />
        <Route path="/users" element={<UsersPage />} />
      </Routes>
    </AppShell>
  );
}

export default function App() {
  return (
    <Router>
      <AppLayout />
    </Router>
  );
}

