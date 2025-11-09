import { useState, useEffect } from 'react';
import {
  Container,
  Title,
  Button,
  Table,
  Card,
  Text,
  Modal,
  TextInput,
  Group,
} from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { IconPlus } from '@tabler/icons-react';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

export default function UsersPage() {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [formData, setFormData] = useState({ username: '', email: '' });

  useEffect(() => {
    fetchUsers();
  }, []);

  const fetchUsers = async () => {
    try {
      const response = await fetch(`${API_URL}/api/users`);
      if (response.ok) {
        const data = await response.json();
        setUsers(data);
      }
    } catch (error) {
      notifications.show({
        title: 'Error',
        message: 'Failed to fetch users',
        color: 'red',
      });
    } finally {
      setLoading(false);
    }
  };

  const createUser = async () => {
    try {
      const response = await fetch(`${API_URL}/api/users`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData),
      });

      if (response.ok) {
        notifications.show({
          title: 'Success',
          message: 'User created successfully',
          color: 'green',
        });
        setCreateModalOpen(false);
        setFormData({ username: '', email: '' });
        fetchUsers();
      } else {
        const error = await response.json();
        notifications.show({
          title: 'Error',
          message: error.detail || 'Failed to create user',
          color: 'red',
        });
      }
    } catch (error) {
      notifications.show({
        title: 'Error',
        message: 'Failed to create user',
        color: 'red',
      });
    }
  };

  if (loading) {
    return <Container><Text>Loading...</Text></Container>;
  }

  return (
    <Container>
      <Group justify="space-between" mb="md">
        <Title order={2}>Users</Title>
        <Button
          leftSection={<IconPlus />}
          onClick={() => setCreateModalOpen(true)}
        >
          Create User
        </Button>
      </Group>

      {users.length === 0 ? (
        <Card>
          <Text>No users yet. Create your first user to get started!</Text>
        </Card>
      ) : (
        <Table>
          <Table.Thead>
            <Table.Tr>
              <Table.Th>ID</Table.Th>
              <Table.Th>Username</Table.Th>
              <Table.Th>Email</Table.Th>
              <Table.Th>Created</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {users.map((user) => (
              <Table.Tr key={user.id}>
                <Table.Td>{user.id}</Table.Td>
                <Table.Td>{user.username}</Table.Td>
                <Table.Td>{user.email}</Table.Td>
                <Table.Td>
                  {new Date(user.created_at).toLocaleDateString()}
                </Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      )}

      <Modal
        opened={createModalOpen}
        onClose={() => setCreateModalOpen(false)}
        title="Create New User"
      >
        <TextInput
          label="Username"
          placeholder="Enter username"
          value={formData.username}
          onChange={(e) => setFormData({ ...formData, username: e.target.value })}
          mb="md"
          required
        />
        <TextInput
          label="Email"
          type="email"
          placeholder="Enter email"
          value={formData.email}
          onChange={(e) => setFormData({ ...formData, email: e.target.value })}
          mb="md"
          required
        />
        <Group justify="flex-end">
          <Button variant="subtle" onClick={() => setCreateModalOpen(false)}>
            Cancel
          </Button>
          <Button
            onClick={createUser}
            disabled={!formData.username || !formData.email}
          >
            Create
          </Button>
        </Group>
      </Modal>
    </Container>
  );
}

