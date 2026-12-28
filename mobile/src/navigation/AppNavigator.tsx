import React, { useState } from 'react';
import { View, TouchableOpacity, StyleSheet, Text } from 'react-native';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { Ionicons, MaterialCommunityIcons } from '@expo/vector-icons';
import { COLORS } from '../constants/colors';

import { HomeScreen } from '../screens/HomeScreen';
import { ReportIssueScreen } from '../screens/ReportIssueScreen';
import { TrackIssueScreen } from '../screens/TrackIssueScreen';
import { NearbyIssuesScreen } from '../screens/NearbyIssuesScreen';
import { ProfileScreen } from '../screens/ProfileScreen';
import { LoginScreen } from '../screens/LoginScreen';
import { RegisterScreen } from '../screens/RegisterScreen';
import { ChatbotModal } from '../components/ChatbotModal';
import { ChatAction } from '../types';

const Tab = createBottomTabNavigator();
const Stack = createNativeStackNavigator();

interface MainTabsProps {
  user: any;
  onLogout: () => void;
  navigationRef?: any;
  currentRouteName?: string;
}

export const MainTabs: React.FC<MainTabsProps> = ({
  user,
  onLogout,
  navigationRef,
  currentRouteName,
}) => {
  const [chatVisible, setChatVisible] = useState(false);
  const [unreadLiveCount, setUnreadLiveCount] = useState(0);

  const handleNavigateAction = (action: ChatAction) => {
    if (action.type === 'NAVIGATE' && action.screen && navigationRef?.isReady?.()) {
      navigationRef.navigate(action.screen, action.params || {});
    } else if (action.type === 'REFRESH_DATA' && navigationRef?.isReady?.()) {
      navigationRef.navigate('Tracking', { refreshedAt: Date.now() });
    }
  };

  return (
    <View style={{ flex: 1 }}>
      <Tab.Navigator
      screenOptions={({ route }) => ({
        headerShown: true,
        headerStyle: { backgroundColor: COLORS.surface },
        headerTitleStyle: { fontWeight: '800', color: COLORS.dark },
        tabBarActiveTintColor: COLORS.primary,
        tabBarInactiveTintColor: COLORS.textMuted,
        tabBarStyle: {
          backgroundColor: COLORS.surface,
          borderTopColor: COLORS.border,
          height: 60,
          paddingBottom: 8,
          paddingTop: 6,
        },
        tabBarIcon: ({ focused, color, size }) => {
          let iconName: keyof typeof Ionicons.glyphMap = 'home';

          if (route.name === 'HomeTab') {
            iconName = focused ? 'home' : 'home-outline';
          } else if (route.name === 'Report') {
            iconName = focused ? 'camera' : 'camera-outline';
          } else if (route.name === 'Tracking') {
            iconName = focused ? 'time' : 'time-outline';
          } else if (route.name === 'Nearby') {
            iconName = focused ? 'navigate' : 'navigate-outline';
          } else if (route.name === 'Profile') {
            iconName = focused ? 'person' : 'person-outline';
          }

          return <Ionicons name={iconName} size={size || 22} color={color} />;
        },
      })}
    >
      <Tab.Screen
        name="HomeTab"
        options={{ headerShown: false, tabBarLabel: 'Home' }}
      >
        {(props) => <HomeScreen {...props} user={user} onOpenChat={() => setChatVisible(true)} />}
      </Tab.Screen>

      <Tab.Screen
        name="Report"
        component={ReportIssueScreen}
        options={{
          title: 'Report Civic Issue',
          tabBarLabel: 'Report',
          headerStyle: { backgroundColor: COLORS.surface },
        }}
      />

      <Tab.Screen
        name="Tracking"
        component={TrackIssueScreen}
        options={{
          title: 'Issue Status & Timeline',
          tabBarLabel: 'Track',
        }}
      />

      <Tab.Screen
        name="Nearby"
        component={NearbyIssuesScreen}
        options={{
          title: 'Nearby Civic Defects',
          tabBarLabel: 'Nearby',
        }}
      />

      <Tab.Screen
        name="Profile"
        options={{
          title: 'Citizen Profile',
          tabBarLabel: 'Profile',
        }}
      >
        {(props) => <ProfileScreen {...props} user={user} onLogout={onLogout} />}
      </Tab.Screen>
    </Tab.Navigator>

      <TouchableOpacity
        activeOpacity={0.88}
        style={fabStyles.fab}
        onPress={() => setChatVisible(true)}
        accessibilityLabel="Open Nagar Sahayak Chatbot"
      >
        <MaterialCommunityIcons name="robot-happy-outline" size={26} color="#FFFFFF" />
        {unreadLiveCount > 0 && (
          <View style={fabStyles.badge}>
            <Text style={fabStyles.badgeText}>{unreadLiveCount}</Text>
          </View>
        )}
      </TouchableOpacity>

      <ChatbotModal
        visible={chatVisible}
        onClose={() => setChatVisible(false)}
        user={user}
        currentScreen={currentRouteName}
        onNavigateAction={handleNavigateAction}
        onLiveEventCountChange={setUnreadLiveCount}
      />
    </View>
  );
};

const fabStyles = StyleSheet.create({
  fab: {
    position: 'absolute',
    right: 16,
    bottom: 76,
    width: 54,
    height: 54,
    borderRadius: 27,
    backgroundColor: COLORS.primary,
    alignItems: 'center',
    justifyContent: 'center',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.25,
    shadowRadius: 8,
    elevation: 6,
    borderWidth: 2,
    borderColor: '#FFFFFF',
  },
  badge: {
    position: 'absolute',
    top: -4,
    right: -4,
    minWidth: 20,
    height: 20,
    borderRadius: 10,
    backgroundColor: '#EF4444',
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 4,
    borderWidth: 1.5,
    borderColor: '#FFFFFF',
  },
  badgeText: {
    color: '#FFFFFF',
    fontSize: 11,
    fontWeight: '800',
  },
});

interface AuthNavigatorProps {
  onAuthSuccess: (user: any) => void;
}

export const AuthNavigator: React.FC<AuthNavigatorProps> = ({ onAuthSuccess }) => {
  return (
    <Stack.Navigator screenOptions={{ headerShown: false }}>
      <Stack.Screen name="Login">
        {(props) => <LoginScreen {...props} onLoginSuccess={onAuthSuccess} />}
      </Stack.Screen>
      <Stack.Screen name="Register">
        {(props) => <RegisterScreen {...props} onRegisterSuccess={onAuthSuccess} />}
      </Stack.Screen>
    </Stack.Navigator>
  );
};
