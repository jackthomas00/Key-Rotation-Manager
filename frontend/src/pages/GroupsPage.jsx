import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Container,
  Title,
  Button,
  Table,
  Card,
  Text,
  Badge,
  Group,
  ActionIcon,
  Modal,
  TextInput,
  Textarea,
} from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { IconPlus, IconEye } from '@tabler/icons-react';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

export default function GroupsPage() {
  const [groups, setGroups] = useState([]);
  const [loading, setLoading] = useState(true);
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [formData, setFormData] = useState({ name: '', description: '' });
  const navigate = useNavigate();

  useEffect(() => {
    fetchGroups();
  }, []);

  const fetchGroups = async () => {
    try {
      const response = await fetch(`${API_URL}/api/groups`);
      if (response.ok) {
        const data = await response.json();
        setGroups(data);
      }
    } catch (error) {
      notifications.show({
        title: 'Error',
        message: 'Failed to fetch groups',
        color: 'red',
      });
    } finally {
      setLoading(false);
    }
  };

  const createGroup = async () => {
    try {
      const response = await fetch(`${API_URL}/api/groups`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData),
      });

      if (response.ok) {
        notifications.show({
          title: 'Success',
          message: 'Group created successfully',
          color: 'green',
        });
        setCreateModalOpen(false);
        setFormData({ name: '', description: '' });
        fetchGroups();
      } else {
        const error = await response.json();
        notifications.show({
          title: 'Error',
          message: error.detail || 'Failed to create group',
          color: 'red',
        });
      }
    } catch (error) {
      notifications.show({
        title: 'Error',
        message: 'Failed to create group',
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
        <Title order={2}>Groups</Title>
        <Button
          leftSection={<IconPlus />}
          onClick={() => setCreateModalOpen(true)}
        >
          Create Group
        </Button>
      </Group>

      {groups.length === 0 ? (
        <Card>
          <Text>No groups yet. Create your first group to get started!</Text>
        </Card>
      ) : (
        <Table>
          <Table.Thead>
            <Table.Tr>
              <Table.Th>Name</Table.Th>
              <Table.Th>Description</Table.Th>
              <Table.Th>Members</Table.Th>
              <Table.Th>Created</Table.Th>
              <Table.Th>Actions</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {groups.map((group) => (
              <Table.Tr key={group.id}>
                <Table.Td>{group.name}</Table.Td>
                <Table.Td>{group.description || '-'}</Table.Td>
                <Table.Td>
                  <Badge>{group.member_count} members</Badge>
                </Table.Td>
                <Table.Td>
                  {new Date(group.created_at).toLocaleDateString()}
                </Table.Td>
                <Table.Td>
                  <ActionIcon
                    variant="subtle"
                    onClick={() => navigate(`/groups/${group.id}`)}
                  >
                    <IconEye />
                  </ActionIcon>
                </Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      )}

      <Modal
        opened={createModalOpen}
        onClose={() => setCreateModalOpen(false)}
        title="Create New Group"
      >
        <TextInput
          label="Group Name"
          placeholder="Enter group name"
          value={formData.name}
          onChange={(e) => setFormData({ ...formData, name: e.target.value })}
          mb="md"
          required
        />
        <Textarea
          label="Description"
          placeholder="Enter group description"
          value={formData.description}
          onChange={(e) => setFormData({ ...formData, description: e.target.value })}
          mb="md"
        />
        <Group justify="flex-end">
          <Button variant="subtle" onClick={() => setCreateModalOpen(false)}>
            Cancel
          </Button>
          <Button onClick={createGroup} disabled={!formData.name}>
            Create
          </Button>
        </Group>
      </Modal>
    </Container>
  );
}

