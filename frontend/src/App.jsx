import { BrowserRouter as Router, Routes, Route, useNavigate } from 'react-router-dom';
import { AppShell, Title, Group, Button } from '@mantine/core';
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
      navbar={{ width: 200, breakpoint: 'sm' }}
      header={{ height: 60 }}
    >
      <AppShell.Header p="md">
        <Group justify="space-between">
          <Title order={3}>Multi-User Key Rotation Manager</Title>
        </Group>
      </AppShell.Header>
      <AppShell.Navbar p="md">
        <AppShell.Section>
          <NavLink to="/" icon={<IconHome />} label="Home" />
          <NavLink to="/groups" icon={<IconKey />} label="Groups" />
          <NavLink to="/users" icon={<IconUsers />} label="Users" />
        </AppShell.Section>
      </AppShell.Navbar>
      <AppShell.Main>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/groups" element={<GroupsPage />} />
          <Route path="/groups/:id" element={<GroupDetailPage />} />
          <Route path="/users" element={<UsersPage />} />
        </Routes>
      </AppShell.Main>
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

