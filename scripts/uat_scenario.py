#!/usr/bin/env python
"""
S1-12 UAT Script: End-to-end user flow validation
Flow: Register -> Discover -> Interact (like/cross/later) -> Send Match Request -> Accept -> Chat -> Unlock

Usage:
    python scripts/uat_scenario.py --api-url http://localhost:8000 --test-user-count 2
"""

import requests
import json
import argparse
import sys
import time
from typing import Dict, Any, Optional

class UATScenario:
    def __init__(self, api_url: str, test_user_count: int = 2):
        self.api_url = api_url.rstrip('/')
        self.base_headers = {
            'Content-Type': 'application/json',
        }
        self.test_users = []
        self.test_user_count = test_user_count
        self.results = {
            'passed': 0,
            'failed': 0,
            'steps': []
        }

    def log(self, msg: str, status: str = 'INFO'):
        timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
        print(f'[{timestamp}] [{status}] {msg}')

    def test_step(self, name: str, success: bool, details: str = ''):
        self.results['steps'].append({
            'name': name,
            'success': success,
            'details': details
        })
        if success:
            self.results['passed'] += 1
            self.log(f'✓ {name}', 'PASS')
        else:
            self.results['failed'] += 1
            self.log(f'✗ {name}: {details}', 'FAIL')

    def register_user(self, index: int) -> Optional[Dict[str, Any]]:
        """Register a test user."""
        email = f'uat_user_{index}_{int(time.time())}@test.com'
        payload = {
            'email': email,
            'password': 'TestPass123!',
            'first_name': f'User{index}',
            'name': f'User{index}Test',
            'mobile': f'98765432{index:02d}',
            'gender': 'M' if index % 2 == 0 else 'F'
        }
        
        try:
            resp = requests.post(
                f'{self.api_url}/api/auth/register',
                json=payload,
                headers=self.base_headers
            )
            
            if resp.status_code == 200:
                data = resp.json()
                user = {
                    'email': email,
                    'password': 'TestPass123!',
                    'id': data.get('profile_id'),
                    'token': data.get('access_token'),
                    'gender': payload['gender']
                }
                self.test_users.append(user)
                self.test_step(
                    f'Register user {index}',
                    True,
                    f'Email: {email}, ID: {user["id"]}'
                )
                return user
            else:
                self.test_step(
                    f'Register user {index}',
                    False,
                    f'Status: {resp.status_code}, Response: {resp.text[:100]}'
                )
                return None
        except Exception as e:
            self.test_step(f'Register user {index}', False, str(e))
            return None

    def verify_otp(self, user: Dict[str, Any]) -> bool:
        """Verify OTP for test user (dev OTP is 123456)."""
        try:
            resp = requests.post(
                f'{self.api_url}/api/auth/verify-otp',
                json={'email': user['email'], 'otp': '123456'},
                headers=self.base_headers
            )
            
            if resp.status_code == 200:
                self.test_step(f'Verify OTP for {user["email"][:20]}...', True)
                return True
            else:
                self.test_step(
                    f'Verify OTP for {user["email"][:20]}...',
                    False,
                    f'Status: {resp.status_code}'
                )
                return False
        except Exception as e:
            self.test_step(f'Verify OTP for {user["email"][:20]}...', False, str(e))
            return False

    def discover_profiles(self, user: Dict[str, Any]) -> bool:
        """Load discover profiles for the user."""
        try:
            headers = {**self.base_headers, 'Authorization': f'Bearer {user["token"]}'}
            resp = requests.get(
                f'{self.api_url}/api/profiles/discover',
                headers=headers
            )
            
            if resp.status_code == 200:
                profiles = resp.json()
                self.test_step(
                    f'Discover profiles for user {user["id"]}',
                    True,
                    f'Found {len(profiles) if isinstance(profiles, list) else 0} profiles'
                )
                return True
            else:
                self.test_step(
                    f'Discover profiles for user {user["id"]}',
                    False,
                    f'Status: {resp.status_code}'
                )
                return False
        except Exception as e:
            self.test_step(f'Discover profiles for user {user["id"]}', False, str(e))
            return False

    def send_match_interaction(self, user: Dict[str, Any], target_id: int, action: str) -> bool:
        """Send a match interaction (like, cross, later)."""
        try:
            headers = {**self.base_headers, 'Authorization': f'Bearer {user["token"]}'}
            payload = {
                'target_profile_id': target_id,
                'action': action
            }
            
            resp = requests.post(
                f'{self.api_url}/api/profiles/interactions',
                json=payload,
                headers=headers
            )
            
            if resp.status_code == 200:
                self.test_step(
                    f'Send interaction ({action}) from user {user["id"]} to {target_id}',
                    True
                )
                return True
            else:
                self.test_step(
                    f'Send interaction ({action}) from user {user["id"]} to {target_id}',
                    False,
                    f'Status: {resp.status_code}'
                )
                return False
        except Exception as e:
            self.test_step(
                f'Send interaction ({action}) from user {user["id"]} to {target_id}',
                False,
                str(e)
            )
            return False

    def send_match_request(self, user: Dict[str, Any], target_id: int) -> Optional[int]:
        """Send a match request to target profile."""
        try:
            headers = {**self.base_headers, 'Authorization': f'Bearer {user["token"]}'}
            
            resp = requests.post(
                f'{self.api_url}/api/engagement/match-requests/{target_id}',
                json={},
                headers=headers
            )
            
            if resp.status_code == 200:
                data = resp.json()
                request_id = data.get('id')
                self.test_step(
                    f'Send match request from user {user["id"]} to {target_id}',
                    True,
                    f'Request ID: {request_id}'
                )
                return request_id
            else:
                self.test_step(
                    f'Send match request from user {user["id"]} to {target_id}',
                    False,
                    f'Status: {resp.status_code}'
                )
                return None
        except Exception as e:
            self.test_step(
                f'Send match request from user {user["id"]} to {target_id}',
                False,
                str(e)
            )
            return None

    def respond_match_request(self, user: Dict[str, Any], request_id: int, action: str) -> bool:
        """Respond to a match request (accept/decline)."""
        try:
            headers = {**self.base_headers, 'Authorization': f'Bearer {user["token"]}'}
            payload = {'action': action}
            
            resp = requests.put(
                f'{self.api_url}/api/engagement/match-requests/{request_id}',
                json=payload,
                headers=headers
            )
            
            if resp.status_code == 200:
                self.test_step(
                    f'Respond to request {request_id} from user {user["id"]} with {action}',
                    True
                )
                return True
            else:
                self.test_step(
                    f'Respond to request {request_id} from user {user["id"]} with {action}',
                    False,
                    f'Status: {resp.status_code}'
                )
                return False
        except Exception as e:
            self.test_step(
                f'Respond to request {request_id} from user {user["id"]} with {action}',
                False,
                str(e)
            )
            return False

    def send_message(self, user: Dict[str, Any], target_id: int, message: str) -> bool:
        """Send a chat message to target profile (after match accepted)."""
        try:
            headers = {**self.base_headers, 'Authorization': f'Bearer {user["token"]}'}
            payload = {
                'receiver_profile_id': target_id,
                'message': message
            }
            
            resp = requests.post(
                f'{self.api_url}/api/engagement/messages/conversations/{target_id}',
                json=payload,
                headers=headers
            )
            
            if resp.status_code == 200:
                self.test_step(
                    f'Send message from user {user["id"]} to {target_id}',
                    True
                )
                return True
            else:
                self.test_step(
                    f'Send message from user {user["id"]} to {target_id}',
                    False,
                    f'Status: {resp.status_code}'
                )
                return False
        except Exception as e:
            self.test_step(
                f'Send message from user {user["id"]} to {target_id}',
                False,
                str(e)
            )
            return False

    def unlock_profile(self, user: Dict[str, Any], target_id: int) -> bool:
        """Unlock a profile to view full details (costs coins)."""
        try:
            headers = {**self.base_headers, 'Authorization': f'Bearer {user["token"]}'}
            payload = {'target_profile_id': target_id}
            
            resp = requests.post(
                f'{self.api_url}/api/profiles/{{profile_id}}/unlock',
                json=payload,
                headers=headers
            )
            
            if resp.status_code == 200:
                self.test_step(
                    f'Unlock profile {target_id} by user {user["id"]}',
                    True
                )
                return True
            else:
                # Unlock may fail if no coins; that's acceptable for UAT
                self.test_step(
                    f'Unlock profile {target_id} by user {user["id"]}',
                    False,
                    f'Status: {resp.status_code} (expected if no coins)'
                )
                return False
        except Exception as e:
            self.test_step(
                f'Unlock profile {target_id} by user {user["id"]}',
                False,
                str(e)
            )
            return False

    def run_flow(self) -> Dict[str, Any]:
        """Execute the full UAT flow."""
        self.log(f'Starting UAT flow with {self.test_user_count} test users')
        self.log(f'API URL: {self.api_url}')
        
        # Step 1: Register users
        self.log('--- PHASE 1: User Registration ---')
        for i in range(self.test_user_count):
            user = self.register_user(i)
            if not user:
                self.log(f'Failed to register user {i}. Stopping flow.', 'ERROR')
                return self.results

        # Step 2: Verify OTP
        self.log('--- PHASE 2: OTP Verification ---')
        for user in self.test_users:
            self.verify_otp(user)

        # Step 3: Discover profiles
        self.log('--- PHASE 3: Profile Discovery ---')
        for user in self.test_users:
            self.discover_profiles(user)

        # Step 4: Send interactions
        self.log('--- PHASE 4: Send Match Interactions ---')
        if len(self.test_users) >= 2:
            for i, user in enumerate(self.test_users):
                target_user = self.test_users[(i + 1) % len(self.test_users)]
                self.send_match_interaction(user, target_user['id'], 'like')

        # Step 5: Send match requests
        self.log('--- PHASE 5: Send Match Requests ---')
        match_requests = {}
        if len(self.test_users) >= 2:
            for i, user in enumerate(self.test_users):
                target_user = self.test_users[(i + 1) % len(self.test_users)]
                request_id = self.send_match_request(user, target_user['id'])
                if request_id:
                    match_requests[request_id] = (user['id'], target_user['id'])

        # Step 6: Respond to match requests
        self.log('--- PHASE 6: Respond to Match Requests ---')
        for request_id, (sender_id, receiver_id) in match_requests.items():
            receiver = next((u for u in self.test_users if u['id'] == receiver_id), None)
            if receiver:
                self.respond_match_request(receiver, request_id, 'accept')

        # Step 7: Send messages
        self.log('--- PHASE 7: Send Chat Messages ---')
        if len(self.test_users) >= 2:
            for i, user in enumerate(self.test_users):
                target_user = self.test_users[(i + 1) % len(self.test_users)]
                self.send_message(user, target_user['id'], f'Hello from user {user["id"]}!')

        # Step 8: Unlock profiles
        self.log('--- PHASE 8: Unlock Profiles ---')
        if len(self.test_users) >= 2:
            for i, user in enumerate(self.test_users):
                target_user = self.test_users[(i + 1) % len(self.test_users)]
                self.unlock_profile(user, target_user['id'])

        return self.results

    def print_summary(self):
        """Print UAT results summary."""
        self.log('', 'INFO')
        self.log('=== UAT RESULTS SUMMARY ===', 'INFO')
        self.log(f'Total Steps: {self.results["passed"] + self.results["failed"]}', 'INFO')
        self.log(f'Passed: {self.results["passed"]}', 'PASS')
        self.log(f'Failed: {self.results["failed"]}', 'FAIL' if self.results['failed'] > 0 else 'PASS')
        
        if self.results['failed'] > 0:
            self.log('Failed Steps:', 'FAIL')
            for step in self.results['steps']:
                if not step['success']:
                    self.log(f'  - {step["name"]}: {step["details"]}', 'FAIL')
        
        self.log('', 'INFO')
        return self.results['failed'] == 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='UAT Scenario for matrimonial app')
    parser.add_argument('--api-url', default='http://localhost:8000',
                        help='Base API URL (default: http://localhost:8000)')
    parser.add_argument('--test-user-count', type=int, default=2,
                        help='Number of test users to create (default: 2)')
    
    args = parser.parse_args()
    
    uat = UATScenario(args.api_url, args.test_user_count)
    uat.run_flow()
    success = uat.print_summary()
    
    sys.exit(0 if success else 1)
