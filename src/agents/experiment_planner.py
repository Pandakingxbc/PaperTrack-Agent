"""
Experiment Planner Agent - Agent 10

Plans experiments, suggests datasets, metrics, baselines,
and generates experiment configurations.
"""
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

from ..utils.llm_client import get_text_llm


class ExperimentPlannerAgent:
    """Agent for planning research experiments"""

    def __init__(
        self,
        llm_client=None,
        output_dir: str = "./experiment_plans",
    ):
        self.llm = llm_client or get_text_llm()
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def suggest_datasets(
        self,
        research_idea: Dict[str, Any],
        related_papers: List[Dict[str, Any]],
        field: str
    ) -> Dict[str, Any]:
        """
        Suggest appropriate datasets for the research

        Args:
            research_idea: Research idea details
            related_papers: Related paper analyses
            field: Research field name

        Returns:
            Dataset suggestions
        """
        # Collect datasets from related papers
        existing_datasets = []
        for paper in related_papers[:10]:
            technical = paper.get("technical_details", {})
            for ds in technical.get("datasets", []):
                if isinstance(ds, dict):
                    existing_datasets.append(ds.get("name", str(ds)))
                else:
                    existing_datasets.append(str(ds))

        prompt = f"""为以下研究想法推荐合适的实验数据集。

研究领域: {field}

研究想法:
{json.dumps(research_idea, ensure_ascii=False, indent=2)}

相关论文使用的数据集:
{json.dumps(list(set(existing_datasets)), ensure_ascii=False)}

请推荐数据集，以 JSON 格式返回:
{{
    "primary_datasets": [
        {{
            "name": "数据集名称",
            "description": "数据集描述",
            "size": "数据规模",
            "source": "来源/下载地址",
            "why_suitable": "为什么适合本研究",
            "preprocessing_notes": "预处理注意事项"
        }}
    ],
    "secondary_datasets": [
        {{
            "name": "数据集名称",
            "description": "描述",
            "purpose": "用于什么目的（如消融实验、泛化性测试）"
        }}
    ],
    "synthetic_data": {{
        "needed": true/false,
        "description": "如果需要合成数据，描述需求",
        "generation_method": "生成方法"
    }},
    "data_collection_needed": {{
        "needed": true/false,
        "description": "如果需要新数据收集，描述需求",
        "estimated_effort": "预估工作量"
    }}
}}

只返回 JSON。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.3)
            return result
        except Exception as e:
            print(f"[Experiment Planner] Dataset suggestion failed: {e}")
            return {"error": str(e)}

    def suggest_baselines(
        self,
        research_idea: Dict[str, Any],
        related_papers: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Suggest baseline methods for comparison

        Args:
            research_idea: Research idea details
            related_papers: Related paper analyses

        Returns:
            Baseline suggestions
        """
        # Collect methods from related papers
        methods = []
        for paper in related_papers[:10]:
            structure = paper.get("structure", {})
            technical = paper.get("technical_details", {})

            methods.append({
                "paper": structure.get("title", paper.get("title", "")),
                "methods": [a.get("name", a) if isinstance(a, dict) else a
                           for a in technical.get("algorithms", [])[:3]]
            })

        prompt = f"""为以下研究想法推荐对比基线方法。

研究想法:
{json.dumps(research_idea, ensure_ascii=False, indent=2)}

相关论文的方法:
{json.dumps(methods, ensure_ascii=False, indent=2)}

请推荐基线方法，以 JSON 格式返回:
{{
    "essential_baselines": [
        {{
            "name": "方法名称",
            "paper": "原论文",
            "reason": "为什么必须比较",
            "implementation": "实现来源（官方代码/第三方库）",
            "expected_comparison": "预期比较结果"
        }}
    ],
    "recommended_baselines": [
        {{
            "name": "方法名称",
            "reason": "推荐理由",
            "difficulty": "实现难度（低/中/高）"
        }}
    ],
    "ablation_baselines": [
        {{
            "name": "消融版本名称",
            "removed_component": "移除的组件",
            "purpose": "验证目的"
        }}
    ],
    "simple_baselines": [
        {{
            "name": "简单基线名称",
            "description": "描述",
            "purpose": "作为下界参考"
        }}
    ]
}}

只返回 JSON。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.3)
            return result
        except Exception as e:
            print(f"[Experiment Planner] Baseline suggestion failed: {e}")
            return {"error": str(e)}

    def design_metrics(
        self,
        research_idea: Dict[str, Any],
        related_papers: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Design evaluation metrics for the research

        Args:
            research_idea: Research idea details
            related_papers: Related paper analyses

        Returns:
            Evaluation metrics design
        """
        # Collect metrics from related papers
        existing_metrics = []
        for paper in related_papers[:10]:
            technical = paper.get("technical_details", {})
            for metric in technical.get("metrics", []):
                if isinstance(metric, dict):
                    existing_metrics.append(metric.get("name", str(metric)))
                else:
                    existing_metrics.append(str(metric))

        prompt = f"""为以下研究设计评估指标体系。

研究想法:
{json.dumps(research_idea, ensure_ascii=False, indent=2)}

相关论文使用的指标:
{json.dumps(list(set(existing_metrics)), ensure_ascii=False)}

请设计评估指标，以 JSON 格式返回:
{{
    "primary_metrics": [
        {{
            "name": "指标名称",
            "formula": "计算公式（如适用）",
            "interpretation": "如何解释",
            "higher_better": true/false,
            "statistical_test": "建议的统计检验方法"
        }}
    ],
    "secondary_metrics": [
        {{
            "name": "指标名称",
            "purpose": "评估目的",
            "when_to_use": "何时使用"
        }}
    ],
    "efficiency_metrics": [
        {{
            "name": "效率指标",
            "measurement": "测量方法"
        }}
    ],
    "qualitative_metrics": [
        {{
            "name": "定性指标",
            "evaluation_method": "评估方法（如用户研究）"
        }}
    ],
    "metric_priorities": "指标优先级说明"
}}

只返回 JSON。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.3)
            return result
        except Exception as e:
            print(f"[Experiment Planner] Metrics design failed: {e}")
            return {"error": str(e)}

    def generate_experiment_plan(
        self,
        research_idea: Dict[str, Any],
        datasets: Dict[str, Any],
        baselines: Dict[str, Any],
        metrics: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate comprehensive experiment plan

        Args:
            research_idea: Research idea
            datasets: Dataset suggestions
            baselines: Baseline suggestions
            metrics: Metrics design

        Returns:
            Complete experiment plan
        """
        prompt = f"""基于以下信息，生成详细的实验计划。

研究想法:
{json.dumps(research_idea, ensure_ascii=False, indent=2)}

数据集:
{json.dumps(datasets, ensure_ascii=False, indent=2)}

基线方法:
{json.dumps(baselines, ensure_ascii=False, indent=2)}

评估指标:
{json.dumps(metrics, ensure_ascii=False, indent=2)}

请生成详细的实验计划，以 JSON 格式返回:
{{
    "experiment_overview": "实验概述",
    "experiments": [
        {{
            "name": "实验名称（如 Main Comparison）",
            "purpose": "实验目的",
            "datasets": ["使用的数据集"],
            "methods": ["对比的方法"],
            "metrics": ["使用的指标"],
            "expected_results": "预期结果",
            "analysis_focus": "分析重点"
        }}
    ],
    "ablation_studies": [
        {{
            "name": "消融实验名称",
            "variants": ["变体列表"],
            "hypothesis": "假设"
        }}
    ],
    "hyperparameter_search": {{
        "method": "搜索方法（Grid/Random/Bayesian）",
        "key_hyperparameters": [
            {{"name": "参数名", "range": "搜索范围"}}
        ],
        "budget": "计算预算"
    }},
    "computational_requirements": {{
        "gpu": "GPU 需求",
        "memory": "内存需求",
        "estimated_time": "预估总时间",
        "parallelization": "并行化策略"
    }},
    "implementation_steps": [
        {{"step": 1, "task": "任务描述", "estimated_days": 3}}
    ],
    "potential_issues": [
        {{"issue": "潜在问题", "mitigation": "缓解措施"}}
    ],
    "success_criteria": "成功标准"
}}

只返回 JSON。"""

        try:
            result = self.llm.generate_json(prompt, temperature=0.4)
            return result
        except Exception as e:
            print(f"[Experiment Planner] Plan generation failed: {e}")
            return {"error": str(e)}

    def generate_config_template(
        self,
        experiment_plan: Dict[str, Any],
        framework: str = "pytorch"
    ) -> str:
        """
        Generate experiment configuration template

        Args:
            experiment_plan: Experiment plan
            framework: ML framework (pytorch/tensorflow)

        Returns:
            Configuration file template
        """
        prompt = f"""基于以下实验计划，生成 {framework} 实验配置文件模板（YAML 格式）。

实验计划:
{json.dumps(experiment_plan, ensure_ascii=False, indent=2)}

请生成一个完整的 YAML 配置文件，包含:
1. 模型配置
2. 数据配置
3. 训练配置
4. 评估配置
5. 日志配置

使用常见的配置结构和合理的默认值。"""

        try:
            config = self.llm.generate(prompt, temperature=0.2)
            return config
        except Exception as e:
            return f"Config generation failed: {str(e)}"

    def analyze(
        self,
        research_idea: Dict[str, Any],
        related_papers: List[Dict[str, Any]],
        field: str = None
    ) -> Dict[str, Any]:
        """
        Generate comprehensive experiment plan

        Args:
            research_idea: Research idea to experiment on
            related_papers: Related paper analyses
            field: Research field name

        Returns:
            Complete experiment planning package
        """
        print(f"\n{'='*60}")
        print(f"[Experiment Planner] Planning experiments...")
        print(f"{'='*60}\n")

        # 1. Suggest datasets
        print("[Experiment Planner] Suggesting datasets...")
        datasets = self.suggest_datasets(research_idea, related_papers, field or "Research")

        # 2. Suggest baselines
        print("[Experiment Planner] Suggesting baselines...")
        baselines = self.suggest_baselines(research_idea, related_papers)

        # 3. Design metrics
        print("[Experiment Planner] Designing evaluation metrics...")
        metrics = self.design_metrics(research_idea, related_papers)

        # 4. Generate experiment plan
        print("[Experiment Planner] Generating experiment plan...")
        experiment_plan = self.generate_experiment_plan(
            research_idea, datasets, baselines, metrics
        )

        # 5. Generate config template
        print("[Experiment Planner] Generating configuration template...")
        config_template = self.generate_config_template(experiment_plan)

        # Compile results
        result = {
            "field": field,
            "research_idea": research_idea,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "datasets": datasets,
            "baselines": baselines,
            "metrics": metrics,
            "experiment_plan": experiment_plan,
            "config_template": config_template
        }

        # Save results
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        field_str = field.replace(" ", "_") if field else "general"
        idea_name = research_idea.get("title", "untitled")[:30].replace(" ", "_")

        # Save JSON
        json_path = self.output_dir / f"experiment_plan_{idea_name}_{timestamp_str}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            # Don't save config in JSON
            save_data = {k: v for k, v in result.items() if k != "config_template"}
            json.dump(save_data, f, indent=2, ensure_ascii=False)

        # Save config template
        config_path = self.output_dir / f"config_{idea_name}_{timestamp_str}.yaml"
        with open(config_path, "w", encoding="utf-8") as f:
            f.write(config_template)

        # Save as Markdown document
        md_path = self.output_dir / f"experiment_plan_{idea_name}_{timestamp_str}.md"
        self._save_as_markdown(result, md_path)

        result["json_path"] = str(json_path)
        result["config_path"] = str(config_path)
        result["markdown_path"] = str(md_path)

        print(f"[Experiment Planner] Results saved to: {json_path}")

        return result

    def _save_as_markdown(self, result: Dict[str, Any], path: Path):
        """Save experiment plan as markdown document"""
        idea = result.get("research_idea", {})
        plan = result.get("experiment_plan", {})

        doc = f"""# Experiment Plan: {idea.get('title', 'Untitled')}

*Generated by PaperTrack-Agent Experiment Planner*
*{result.get('timestamp', '')}*

---

## Overview

{plan.get('experiment_overview', 'No overview available.')}

---

## Datasets

"""
        datasets = result.get("datasets", {})
        for ds in datasets.get("primary_datasets", []):
            doc += f"### {ds.get('name', 'Unknown')}\n\n"
            doc += f"- **Description**: {ds.get('description', 'N/A')}\n"
            doc += f"- **Size**: {ds.get('size', 'N/A')}\n"
            doc += f"- **Source**: {ds.get('source', 'N/A')}\n"
            doc += f"- **Why Suitable**: {ds.get('why_suitable', 'N/A')}\n\n"

        doc += """---

## Baselines

### Essential Baselines

"""
        baselines = result.get("baselines", {})
        for bl in baselines.get("essential_baselines", []):
            doc += f"- **{bl.get('name', 'Unknown')}** ({bl.get('paper', 'N/A')})\n"
            doc += f"  - Reason: {bl.get('reason', 'N/A')}\n"
            doc += f"  - Implementation: {bl.get('implementation', 'N/A')}\n\n"

        doc += """### Ablation Variants

"""
        for ab in baselines.get("ablation_baselines", []):
            doc += f"- **{ab.get('name', 'Unknown')}**: {ab.get('purpose', 'N/A')}\n"

        doc += """

---

## Evaluation Metrics

### Primary Metrics

"""
        metrics = result.get("metrics", {})
        for m in metrics.get("primary_metrics", []):
            doc += f"- **{m.get('name', 'Unknown')}**\n"
            if m.get("formula"):
                doc += f"  - Formula: `{m['formula']}`\n"
            doc += f"  - Higher is better: {m.get('higher_better', 'N/A')}\n\n"

        doc += """---

## Experiments

"""
        for exp in plan.get("experiments", []):
            doc += f"### {exp.get('name', 'Experiment')}\n\n"
            doc += f"**Purpose**: {exp.get('purpose', 'N/A')}\n\n"
            doc += f"**Datasets**: {', '.join(exp.get('datasets', []))}\n\n"
            doc += f"**Methods**: {', '.join(exp.get('methods', []))}\n\n"
            doc += f"**Expected Results**: {exp.get('expected_results', 'N/A')}\n\n"

        doc += """---

## Implementation Timeline

"""
        for step in plan.get("implementation_steps", []):
            doc += f"{step.get('step', '?')}. {step.get('task', 'Unknown')} "
            doc += f"(~{step.get('estimated_days', '?')} days)\n"

        doc += f"""

---

## Computational Requirements

- **GPU**: {plan.get('computational_requirements', {}).get('gpu', 'N/A')}
- **Memory**: {plan.get('computational_requirements', {}).get('memory', 'N/A')}
- **Estimated Time**: {plan.get('computational_requirements', {}).get('estimated_time', 'N/A')}

---

## Success Criteria

{plan.get('success_criteria', 'To be defined.')}

---

*This experiment plan was generated by AI. Please review and adjust based on your specific requirements.*
"""

        with open(path, "w", encoding="utf-8") as f:
            f.write(doc)


# Standalone test
if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))

    agent = ExperimentPlannerAgent()

    # Test with sample data
    sample_idea = {
        "title": "Graph-Enhanced Multi-Agent Communication",
        "motivation": "Current multi-agent systems lack efficient communication",
        "approach": "Use graph neural networks for adaptive communication",
        "expected_contribution": "Improved coordination in large-scale systems"
    }

    sample_papers = [
        {
            "title": "QMIX Paper",
            "technical_details": {
                "algorithms": [{"name": "QMIX"}],
                "datasets": [{"name": "SMAC"}],
                "metrics": [{"name": "Win Rate"}]
            }
        }
    ]

    result = agent.analyze(sample_idea, sample_papers, field="Multi-Agent Systems")
    print(f"\nExperiment plan complete. Saved to: {result.get('markdown_path')}")
