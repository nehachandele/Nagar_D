import React, { useState } from 'react';
import { StatusBar } from 'expo-status-bar';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { NavigationContainer, useNavigationContainerRef } from '@react-navigation/native';
import { AuthNavigator, MainTabs } from './src/navigation/AppNavigator';

export default function App() {
  const [currentUser, setCurrentUser] = useState<any>(null);
  const [currentRouteName, setCurrentRouteName] = useState<string>('HomeTab');
  const navigationRef = useNavigationContainerRef();

  const handleAuthSuccess = (userData: any) => {
    setCurrentUser(userData);
  };

  const handleLogout = () => {
    setCurrentUser(null);
  };

  return (
    <SafeAreaProvider>
      <NavigationContainer
        ref={navigationRef}
        onReady={() => {
          setCurrentRouteName(navigationRef.getCurrentRoute()?.name || 'HomeTab');
        }}
        onStateChange={() => {
          setCurrentRouteName(navigationRef.getCurrentRoute()?.name || 'HomeTab');
        }}
      >
        <StatusBar style="dark" />
        {currentUser ? (
          <MainTabs
            user={currentUser}
            onLogout={handleLogout}
            navigationRef={navigationRef}
            currentRouteName={currentRouteName}
          />
        ) : (
          <AuthNavigator onAuthSuccess={handleAuthSuccess} />
        )}
      </NavigationContainer>
    </SafeAreaProvider>
  );
}
