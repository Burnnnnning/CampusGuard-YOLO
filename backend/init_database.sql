CREATE DATABASE yolo_detection;

USE yolo_detection;

DROP TABLE IF EXISTS events;
DROP TABLE IF EXISTS camera;

CREATE TABLE `camera` (
    `id` INT(11) NOT NULL AUTO_INCREMENT,
    `name` VARCHAR(100) NOT NULL COMMENT '摄像头名称',
    `url` VARCHAR(512) NOT NULL COMMENT '视频源地址',
    `location` VARCHAR(255) COMMENT '位置描述',
    `status` VARCHAR(20) DEFAULT 'stopped' COMMENT '状态: running(运行中) / stopped(已停止) / deleted(已删除，软删除)',
    `source_type` VARCHAR(20) DEFAULT 'file' COMMENT '视频源类型: rtsp 或 file',
    PRIMARY KEY (`id`)
);

CREATE TABLE `events` (
    `id` INT(11) NOT NULL AUTO_INCREMENT,
    `camera_id` INT(11) NOT NULL COMMENT '摄像头ID',
    `anomaly_type` VARCHAR(50) NOT NULL COMMENT '异常类型',
    `confidence` FLOAT COMMENT '置信度',
    `screenshot_path` VARCHAR(512) COMMENT '截图路径',
    `status` VARCHAR(20) DEFAULT 'pending' COMMENT '事件状态: pending(待处理) 或 processed(已处理)',
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    PRIMARY KEY (`id`),
    CONSTRAINT `fk_events_camera` FOREIGN KEY (`camera_id`) REFERENCES `camera` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
);

INSERT INTO `camera` (`name`, `url`, `location`, `status`, `source_type`) 
VALUES ('操场入口', 'videos/video01.mp4', '操场入口处', 'stopped', 'file');

INSERT INTO `camera` (`name`, `url`, `location`, `status`, `source_type`) 
VALUES ('教学楼走廊', 'videos/video02.mp4', '教学楼一层走廊', 'stopped', 'file');
