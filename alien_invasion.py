import sys
import random
from time import sleep
import pygame
from settings import Settings
from game_stats import GameStats
from scoreboard import Scoreboard
from button import Button
from ship import Ship
from bullet import Bullet
from alien import Alien
from explosion import Explosion  
from powerup import PowerUp

class AlienInvasion:
    """Overall class to manage game assets and behavior."""

    def __init__(self):
        """Initialize the game, and create game resources."""
        pygame.init()
        pygame.mixer.init()

        self.clock = pygame.time.Clock()
        self.settings = Settings()

        self.screen = pygame.display.set_mode(
            (self.settings.screen_width, self.settings.screen_height))
        pygame.display.set_caption("Alien Invasion")

        # Load background image
        try:
            self.bg_image = pygame.image.load(self.settings.bg_image_path).convert()
            self.bg_image = pygame.transform.scale(self.bg_image, 
                                                   (self.settings.screen_width, self.settings.screen_height * 2))
        except pygame.error:
            print(f"Warning: Could not load background image {self.settings.bg_image_path}. Using solid color.")
            self.bg_image = None
        self.bg_y = 0

        # Load sounds
        try:
            self.sound_laser = pygame.mixer.Sound(self.settings.sound_laser_path)
            self.sound_explosion = pygame.mixer.Sound(self.settings.sound_explosion_path)
            self.sound_powerup = pygame.mixer.Sound(self.settings.sound_powerup_path)
        except pygame.error:
            print("Warning: Could not load sound files. Sounds will be disabled.")
            self.sound_laser = None
            self.sound_explosion = None
            self.sound_powerup = None

        # Create an instance to store game statistics and scoreboard
        self.stats = GameStats(self)
        self.sb = Scoreboard(self)

        self.ship = Ship(self)
        self.bullets = pygame.sprite.Group()
        self.aliens = pygame.sprite.Group()
        self.explosions = pygame.sprite.Group() 
        self.powerups = pygame.sprite.Group()

        self._create_fleet()

        # Start game in inactive state
        self.game_active = False

        # Make the Play button
        self.play_button = Button(self, "Play")

        # 字体用于游戏显示
        self.font = pygame.font.SysFont(None, 48)

    def run_game(self):
        """Start the main loop for the game."""
        while True:
            self._check_events()

            if self.game_active:
                self.ship.update()
                self._update_bullets()
                self._update_aliens()
                self._update_explosions()
                self._update_powerups()
                self._scroll_background()

            self._update_screen()
            self.clock.tick(60)

    def _check_events(self):
        """Respond to keypresses and mouse events."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                sys.exit()
            elif event.type == pygame.KEYDOWN:
                self._check_keydown_events(event)
            elif event.type == pygame.KEYUP:
                self._check_keyup_events(event)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mouse_pos = pygame.mouse.get_pos()
                self._check_play_button(mouse_pos)

    def _check_play_button(self, mouse_pos):
        """Start new game when player clicks Play."""
        button_clicked = self.play_button.rect.collidepoint(mouse_pos)
        if button_clicked and not self.game_active:
            self.settings.initialize_dynamic_settings()
            self.stats.reset_stats()
            self.sb.prep_score()
            self.sb.prep_level()
            self.sb.prep_ships()
            
            # Reset game state
            self.aliens.empty()
            self.bullets.empty()
            self.powerups.empty()
            self.explosions.empty()

            self._create_fleet()
            self.ship.center_ship()

            self.game_active = True
            pygame.mouse.set_visible(False)

    def _check_keydown_events(self, event):
        """Respond to keypresses."""
        if event.key == pygame.K_RIGHT:
            self.ship.moving_right = True
        elif event.key == pygame.K_LEFT:
            self.ship.moving_left = True
        elif event.key == pygame.K_SPACE:
            self._fire_bullet()
        elif event.key == pygame.K_p and not self.game_active:
            self._check_play_button(self.play_button.rect.center)
        elif event.key == pygame.K_ESCAPE:
            sys.exit()

    def _check_keyup_events(self, event):
        """Respond to key releases."""
        if event.key == pygame.K_RIGHT:
            self.ship.moving_right = False
        elif event.key == pygame.K_LEFT:
            self.ship.moving_left = False

    def _fire_bullet(self):
        """Create a new bullet and add it to the bullets group."""
        if self.game_active and len(self.bullets) < self.settings.bullets_allowed:
            new_bullet = Bullet(self)
            self.bullets.add(new_bullet)
            if self.sound_laser:
                self.sound_laser.play()

    def _update_bullets(self):
        """Update position of bullets and get rid of old bullets."""
        self.bullets.update()
        for bullet in self.bullets.copy():
            if bullet.rect.bottom <= 0:
                self.bullets.remove(bullet)
                
        self._check_bullet_alien_collisions()

    def _check_bullet_alien_collisions(self):
        """Respond to bullet-alien collisions."""
        collisions = pygame.sprite.groupcollide(
            self.bullets, self.aliens, True, True)

        if collisions:
            for aliens_hit in collisions.values():
                for alien in aliens_hit:
                    self._add_explosion(alien.rect.center, 'bullet')
                    self.stats.score += alien.points
                    self._drop_powerup_if_chance(alien.rect.center)
            self.sb.prep_score()
            self.sb.check_high_score()
            if self.sound_explosion:
                self.sound_explosion.play()

        if not self.aliens:
            self._start_new_level()

    def _add_explosion(self, center, explosion_type='bullet'):
        """Add an explosion effect at the given center position."""
        new_explosion = Explosion(self, center, explosion_type)
        self.explosions.add(new_explosion)

    def _drop_powerup_if_chance(self, center_pos):
        """有一定几率掉落道具"""
        if random.random() < self.settings.powerup_drop_rate:
            new_powerup = PowerUp(self, center_pos)
            self.powerups.add(new_powerup)

    def _start_new_level(self):
        """Start a new level when all aliens are destroyed."""
        self.bullets.empty()
        self._create_fleet()
        self.settings.increase_speed()

        # Increase level.
        self.stats.level += 1
        self.sb.prep_level()

    def _update_aliens(self):
        """
        Check if the fleet is at an edge,
          then update the positions of all aliens in the fleet.
        """
        self._check_fleet_edges()
        self.aliens.update()

        # Look for alien-ship collisions.
        if pygame.sprite.spritecollideany(self.ship, self.aliens):
            self._ship_hit()

        # Look for aliens hitting the bottom of the screen.
        self._check_aliens_bottom()

    def _create_fleet(self):
        """Create the fleet of aliens."""
        # Create an alien and find the number of aliens in a row.
        # Spacing between each alien is equal to one alien width.
        alien = Alien(self)
        alien_width, alien_height = alien.rect.size
        available_space_x = self.settings.screen_width - (2 * alien_width)
        number_aliens_x = available_space_x // (2 * alien_width)

        # Determine the number of rows of aliens that fit on the screen.
        ship_height = self.ship.rect.height
        available_space_y = (self.settings.screen_height -
                             (3 * alien_height) - ship_height)
        number_rows = available_space_y // (2 * alien_height)

        # Create the full fleet of aliens.
        for row_number in range(number_rows):
            for alien_number in range(number_aliens_x):
                self._create_alien(alien_number, row_number)

    def _create_alien(self, alien_number, row_number):
        """Create an alien and place it in the row."""
        alien = Alien(self)
        alien_width, alien_height = alien.rect.size
        alien.x = alien_width + 2 * alien_width * alien_number
        alien.rect.x = alien.x
        alien.rect.y = alien_height + 2 * alien_height * row_number
        self.aliens.add(alien)

    def _check_fleet_edges(self):
        """Respond appropriately if any aliens have reached an edge."""
        for alien in self.aliens.sprites():
            if alien.check_edges():
                self._change_fleet_direction()
                break

    def _change_fleet_direction(self):
        """Drop the entire fleet and change the fleet's direction."""
        for alien in self.aliens.sprites():
            alien.rect.y += self.settings.fleet_drop_speed
        self.settings.fleet_direction *= -1

    def _ship_hit(self):
        """Respond to the ship being hit by an alien."""
        if self.stats.ships_left > 0:
            # Decrement ships_left, and update scoreboard.
            self.stats.ships_left -= 1
            self.sb.prep_ships()
            
            # Create explosion at ship position
            self._add_explosion(self.ship.rect.center, 'ship')
            
            # Pause.
            sleep(0.5)
        else:
            self.game_active = False
            pygame.mouse.set_visible(True)

        # Get rid of any remaining aliens and bullets.
        self.aliens.empty()
        self.bullets.empty()
        self.explosions.empty()

        # Create a new fleet and center the ship.
        self._create_fleet()
        self.ship.center_ship()

        # Pause.
        sleep(0.5)

    def _check_aliens_bottom(self):
        """Check if any aliens have reached the bottom of the screen."""
        screen_rect = self.screen.get_rect()
        for alien in self.aliens.sprites():
            if alien.rect.bottom >= screen_rect.bottom:
                # Treat this the same as if the ship got hit.
                self._ship_hit()
                break

    def _update_explosions(self):
        """更新爆炸效果"""
        self.explosions.update()
        for explosion in self.explosions:
            explosion.draw(self.screen)

    def _update_powerups(self):
        """更新道具位置并检测碰撞"""
        self.powerups.update()
        
        # 移除超出屏幕的道具
        for powerup in self.powerups.copy():
            if powerup.rect.top > self.settings.screen_height:
                self.powerups.remove(powerup)
                
        # 检测道具与飞船的碰撞
        if pygame.sprite.spritecollideany(self.ship, self.powerups):
            powerup = pygame.sprite.spritecollideany(self.ship, self.powerups)
            if powerup:
                # 处理道具效果（这里可以根据需要扩展）
                self.stats.score += 100  # 临时效果：加100分
                self.sb.prep_score()
                self.sb.check_high_score()
                
                if self.sound_powerup:
                    self.sound_powerup.play()
                    
                powerup.kill()
        
        # 绘制道具
        for powerup in self.powerups:
            powerup.draw(self.screen)

    def _scroll_background(self):
        """滚动背景"""
        if self.bg_image:
            self.bg_y += self.settings.bg_scroll_speed
            if self.bg_y >= self.settings.screen_height:
                self.bg_y = 0
                
            self.screen.blit(self.bg_image, (0, self.bg_y - self.settings.screen_height))
            self.screen.blit(self.bg_image, (0, self.bg_y))
        else:
            self.screen.fill(self.settings.bg_color)

    def _update_screen(self):
        """Update images on the screen, and flip to the new screen."""
        # 绘制背景
        if not self.bg_image:
            self.screen.fill(self.settings.bg_color)
        
        # 绘制飞船
        self.ship.blitme()
        
        # 绘制子弹
        for bullet in self.bullets.sprites():
            bullet.draw_bullet()
        
        # 绘制外星人
        self.aliens.draw(self.screen)
        
        # 绘制爆炸
        self._update_explosions()
        
        # 绘制道具
        self._update_powerups()

        # Draw the score information.
        self.sb.show_score()

        # Draw the play button if the game is inactive.
        if not self.game_active:
            self.play_button.draw_button()

        pygame.display.flip()

if __name__ == '__main__':
    # Make a game instance, and run the game.
    ai = AlienInvasion()
    ai.run_game()