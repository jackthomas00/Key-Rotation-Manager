import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Container,
  Title,
  Button,
  Card,
  Text,
  Badge,
  Group,
  Table,
  Select,
  Stack,
  Divider,
} from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { IconUserPlus, IconUserMinus, IconRefresh, IconKey } from '@tabler/icons-react';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

export default function GroupDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [group, setGroup] = useState(null);
  const [users, setUsers] = useState([]);
  const [encryptedKeys, setEncryptedKeys] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedUser, setSelectedUser] = useState(null);
  const [addingUser, setAddingUser] = useState(false);
  const [showEncryptedKeys, setShowEncryptedKeys] = useState(false);

  useEffect(() => {
    fetchGroup();
    fetchUsers();
    fetchEncryptedKeys();
  }, [id]);

  const fetchGroup = async () => {
    try {
      const response = await fetch(`${API_URL}/api/groups/${id}`);
      if (response.ok) {
        const data = await response.json();
        setGroup(data);
      } else {
        notifications.show({
          title: 'Error',
          message: 'Group not found',
          color: 'red',
        });
        navigate('/groups');
      }
    } catch (error) {
      notifications.show({
        title: 'Error',
        message: 'Failed to fetch group',
        color: 'red',
      });
    } finally {
      setLoading(false);
    }
  };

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
    }
  };

  const fetchEncryptedKeys = async () => {
    try {
      const response = await fetch(`${API_URL}/api/groups/${id}/encrypted-keys`);
      if (response.ok) {
        const data = await response.json();
        setEncryptedKeys(data);
      }
    } catch (error) {
      // Silently fail - encrypted keys are optional
    }
  };

  const addUser = async () => {
    if (!selectedUser) return;

    setAddingUser(true);
    try {
      const response = await fetch(`${API_URL}/api/groups/${id}/users`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: parseInt(selectedUser) }),
      });

      if (response.ok) {
        const rotation = await response.json();
        notifications.show({
          title: 'Success',
          message: `User added! Key rotated for ${rotation.affected_users.length} members.`,
          color: 'green',
        });
        setSelectedUser(null);
        fetchGroup();
        fetchEncryptedKeys();
        fetchEncryptedKeys();
      } else {
        const error = await response.json();
        notifications.show({
          title: 'Error',
          message: error.detail || 'Failed to add user',
          color: 'red',
        });
      }
    } catch (error) {
      notifications.show({
        title: 'Error',
        message: 'Failed to add user',
        color: 'red',
      });
    } finally {
      setAddingUser(false);
    }
  };

  const removeUser = async (userId) => {
    try {
      const response = await fetch(`${API_URL}/api/groups/${id}/users/${userId}`, {
        method: 'DELETE',
      });

      if (response.ok) {
        const rotation = await response.json();
        notifications.show({
          title: 'Success',
          message: `User removed! Key rotated for ${rotation.affected_users.length} remaining members.`,
          color: 'green',
        });
        fetchGroup();
        fetchEncryptedKeys();
      } else {
        const error = await response.json();
        notifications.show({
          title: 'Error',
          message: error.detail || 'Failed to remove user',
          color: 'red',
        });
      }
    } catch (error) {
      notifications.show({
        title: 'Error',
        message: 'Failed to remove user',
        color: 'red',
      });
    }
  };

  const rotateKey = async () => {
    try {
      const response = await fetch(`${API_URL}/api/groups/${id}/rotate`, {
        method: 'POST',
      });

      if (response.ok) {
        const rotation = await response.json();
        notifications.show({
          title: 'Success',
          message: `Key rotated! Affected ${rotation.affected_users.length} members.`,
          color: 'green',
        });
        fetchGroup();
        fetchEncryptedKeys();
      } else {
        notifications.show({
          title: 'Error',
          message: 'Failed to rotate key',
          color: 'red',
        });
      }
    } catch (error) {
      notifications.show({
        title: 'Error',
        message: 'Failed to rotate key',
        color: 'red',
      });
    }
  };

  if (loading) {
    return <Container><Text>Loading...</Text></Container>;
  }

  if (!group) {
    return null;
  }

  // Filter out users who are already members
  const availableUsers = users.filter(
    (user) => !group.members.some((member) => member.id === user.id)
  );

  return (
    <Container>
      <Group justify="space-between" mb="md">
        <Title order={2}>{group.name}</Title>
        <Button
          leftSection={<IconRefresh />}
          variant="light"
          onClick={rotateKey}
        >
          Rotate Key
        </Button>
      </Group>

      {group.description && (
        <Card mb="md">
          <Text>{group.description}</Text>
        </Card>
      )}

      <Card mb="md">
        <Title order={4} mb="md">Add Member</Title>
        <Group>
          <Select
            placeholder="Select a user"
            data={availableUsers.map((user) => ({
              value: user.id.toString(),
              label: `${user.username} (${user.email})`,
            }))}
            value={selectedUser}
            onChange={setSelectedUser}
            style={{ flex: 1 }}
            disabled={availableUsers.length === 0}
          />
          <Button
            leftSection={<IconUserPlus />}
            onClick={addUser}
            disabled={!selectedUser || addingUser}
            loading={addingUser}
          >
            Add User
          </Button>
        </Group>
        {availableUsers.length === 0 && (
          <Text size="sm" c="dimmed" mt="xs">
            All users are already members of this group
          </Text>
        )}
      </Card>

      <Card mb="md">
        <Title order={4} mb="md">Members ({group.member_count})</Title>
        {group.members.length === 0 ? (
          <Text c="dimmed">No members yet</Text>
        ) : (
          <Table>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Username</Table.Th>
                <Table.Th>Email</Table.Th>
                <Table.Th>Joined</Table.Th>
                <Table.Th>Actions</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {group.members.map((member) => (
                <Table.Tr key={member.id}>
                  <Table.Td>{member.username}</Table.Td>
                  <Table.Td>{member.email}</Table.Td>
                  <Table.Td>
                    {new Date(member.joined_at).toLocaleString()}
                  </Table.Td>
                  <Table.Td>
                    <Button
                      size="xs"
                      variant="light"
                      color="red"
                      leftSection={<IconUserMinus />}
                      onClick={() => removeUser(member.id)}
                    >
                      Remove
                    </Button>
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        )}
      </Card>

      <Card mb="md">
        <Group justify="space-between" mb="md">
          <Title order={4}>Encrypted Keys (Zero-Knowledge Design)</Title>
          <Button
            variant="subtle"
            size="xs"
            onClick={() => setShowEncryptedKeys(!showEncryptedKeys)}
          >
            {showEncryptedKeys ? 'Hide' : 'Show'} Encrypted Keys
          </Button>
        </Group>
        {showEncryptedKeys ? (
          encryptedKeys.length === 0 ? (
            <Text c="dimmed">No encrypted keys yet. Add members to see encrypted keys.</Text>
          ) : (
            <Stack gap="sm">
              <Text size="sm" c="dimmed" mb="xs">
                Each member has the symmetric key encrypted with their RSA public key.
                The server never sees the plaintext key after encryption (zero-knowledge design).
              </Text>
              <Table>
                <Table.Thead>
                  <Table.Tr>
                    <Table.Th>User</Table.Th>
                    <Table.Th>Encrypted Key (Base64)</Table.Th>
                    <Table.Th>Created</Table.Th>
                  </Table.Tr>
                </Table.Thead>
                <Table.Tbody>
                  {encryptedKeys.map((encKey) => (
                    <Table.Tr key={`${encKey.user_id}-${encKey.key_rotation_id}`}>
                      <Table.Td>
                        <Group gap="xs">
                          <IconKey size={16} />
                          <Text fw={500}>{encKey.username}</Text>
                        </Group>
                      </Table.Td>
                      <Table.Td>
                        <Text
                          size="xs"
                          style={{
                            fontFamily: 'monospace',
                            wordBreak: 'break-all',
                            maxWidth: '400px',
                          }}
                        >
                          {encKey.encrypted_key.substring(0, 60)}...
                        </Text>
                      </Table.Td>
                      <Table.Td>
                        <Text size="sm">
                          {new Date(encKey.created_at).toLocaleString()}
                        </Text>
                      </Table.Td>
                    </Table.Tr>
                  ))}
                </Table.Tbody>
              </Table>
            </Stack>
          )
        ) : (
          <Text size="sm" c="dimmed">
            Click "Show Encrypted Keys" to view how each member's symmetric key is encrypted with their public key.
          </Text>
        )}
      </Card>

      <Card>
        <Title order={4} mb="md">Key Rotation History</Title>
        {group.key_rotations.length === 0 ? (
          <Text c="dimmed">No key rotations yet</Text>
        ) : (
          <Stack gap="sm">
            {group.key_rotations.map((rotation, index) => (
              <div key={rotation.id}>
                <Group gap="sm" mb="xs">
                  <IconRefresh size={16} />
                  <Badge color={
                    rotation.reason === 'user_joined' ? 'green' :
                    rotation.reason === 'user_left' ? 'red' : 'blue'
                  }>
                    {rotation.reason === 'user_joined' ? 'User Joined' :
                     rotation.reason === 'user_left' ? 'User Left' : 'Manual Rotation'}
                  </Badge>
                </Group>
                <Text size="sm" c="dimmed" ml="xl">
                  {new Date(rotation.created_at).toLocaleString()}
                  {rotation.triggered_by_username && (
                    <> • Triggered by {rotation.triggered_by_username}</>
                  )}
                </Text>
                {index < group.key_rotations.length - 1 && <Divider mt="sm" />}
              </div>
            ))}
          </Stack>
        )}
      </Card>
    </Container>
  );
}

